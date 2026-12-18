import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

import pytest

if TYPE_CHECKING:
	from collections.abc import Callable

SCRIPT = (
	Path(__file__).parents[1] / "plugins" / "wind-down" / "skills" / "wind-down" / "deadline.py"
)
SESSION = "0b5e3c1a-9f2d-4c7e-8a61-2d4f6b8c0e17"
OTHER_SESSION = "7d1f9a2b-3c4e-4f5a-9b6c-8d7e6f5a4b3c"


class Run(NamedTuple):
	code: int
	out: str
	err: str


def deadline(temp: Path, *args: str, stdin: str = "") -> Run:
	result = subprocess.run(
		(sys.executable, str(SCRIPT), *args),
		input=stdin,
		capture_output=True,
		text=True,
		check=False,
		env={**os.environ, "TMPDIR": str(temp)},
	)
	return Run(result.returncode, result.stdout, result.stderr)


def bash_call(session: str, command: str, stdout: str) -> str:
	return json.dumps(
		{
			"session_id": session,
			"hook_event_name": "PostToolUse",
			"tool_name": "Bash",
			"tool_input": {"command": command},
			"tool_response": {"stdout": stdout, "stderr": "", "interrupted": False},
		}
	)


def hook(temp: Path, session: str, command: str = "git status", stdout: str = "") -> Run:
	return deadline(temp, "hook", stdin=bash_call(session, command, stdout))


def started(temp: Path, duration: str, session: str = SESSION) -> Run:
	run = deadline(temp, "start", duration)
	hook(temp, session, f"python3 /plugin/deadline.py start {duration}", run.out)
	return run


def stopped(temp: Path, status: str, session: str = SESSION) -> Run:
	run = deadline(temp, "stop", status)
	hook(temp, session, f"python3 /plugin/deadline.py stop {status}", run.out)
	return run


def compaction(
	temp: Path, event: str, trigger: str, instructions: str | None, session: str = SESSION
) -> Run:
	return deadline(
		temp,
		"hook",
		stdin=json.dumps(
			{
				"session_id": session,
				"hook_event_name": event,
				"trigger": trigger,
				"custom_instructions": instructions,
			}
		),
	)


def fields(run: Run) -> dict[str, str]:
	return dict(line.split(": ", 1) for line in run.out.splitlines())


def state_file(temp: Path, session: str = SESSION) -> Path:
	return temp / "wind-down" / session


def test_start_prints_the_deadline_its_cron_minute_and_the_nudge(tmp_path: Path) -> None:
	before = int(time.time())
	run = deadline(tmp_path, "start", "90s")
	after = int(time.time())
	lines = fields(run)
	moment = datetime.fromtimestamp(int(lines["deadline"]) + 59)

	assert run.code == 0
	assert before + 90 <= int(lines["deadline"]) <= after + 90
	assert lines["cron"] == f"{moment.minute} {moment.hour} {moment.day} {moment.month} *"
	assert lines["prompt"].startswith("Wind-down deadline passed")
	assert not (tmp_path / "wind-down").exists()


def test_start_with_no_arguments_defaults_to_five_minutes(tmp_path: Path) -> None:
	before = int(time.time())
	run = deadline(tmp_path, "start", "")
	after = int(time.time())

	assert run.code == 0
	assert before + 300 <= int(fields(run)["deadline"]) <= after + 300


def test_start_gives_children_a_duration_that_start_accepts(tmp_path: Path) -> None:
	children = fields(deadline(tmp_path, "start", "15m"))["children"]
	child = deadline(tmp_path, "start", children)

	assert children == "720s"
	assert child.code == 0


def test_start_rejects_a_malformed_duration(tmp_path: Path) -> None:
	run = deadline(tmp_path, "start", "5ms")

	assert run.code == 2
	assert "duration" in run.err


def test_the_hook_records_a_started_deadline_and_is_silent_before_it(tmp_path: Path) -> None:
	started(tmp_path, "1h")

	assert hook(tmp_path, SESSION) == Run(0, "", "")
	assert state_file(tmp_path).exists()


def test_the_hook_adds_the_cron_prompt_as_context_once_after_the_deadline(tmp_path: Path) -> None:
	prompt = fields(started(tmp_path, "0s"))["prompt"]

	first, second = hook(tmp_path, SESSION), hook(tmp_path, SESSION)

	assert first.code == 0
	assert json.loads(first.out)["hookSpecificOutput"] == {
		"hookEventName": "PostToolUse",
		"additionalContext": prompt,
	}
	assert second == Run(0, "", "")


@pytest.mark.parametrize("status", ["safe", "not-yet"])
def test_stop_prints_the_status_and_ends_the_nudges(tmp_path: Path, status: str) -> None:
	started(tmp_path, "0s")

	assert stopped(tmp_path, status) == Run(0, f"status: {status}\n", "")
	assert hook(tmp_path, SESSION) == Run(0, "", "")


@pytest.mark.parametrize("args", [("stop",), ("stop", "maybe")])
def test_stop_needs_the_status(tmp_path: Path, args: tuple[str, ...]) -> None:
	run = deadline(tmp_path, *args)

	assert run.code == 2
	assert run.err.startswith("usage:")


def test_the_hook_keeps_each_session_to_its_own_deadline(tmp_path: Path) -> None:
	started(tmp_path, "0s", OTHER_SESSION)

	assert hook(tmp_path, SESSION) == Run(0, "", "")
	assert state_file(tmp_path, OTHER_SESSION).exists()


def test_the_hook_reads_deadlines_only_from_this_script(tmp_path: Path) -> None:
	hook(tmp_path, SESSION, "cat notes.txt", "deadline: 0")

	assert hook(tmp_path, SESSION) == Run(0, "", "")
	assert not (tmp_path / "wind-down").exists()


@pytest.mark.parametrize("session", ["", "../escape", "a/b"])
def test_the_hook_ignores_a_session_id_that_is_not_a_file_name(
	tmp_path: Path, session: str
) -> None:
	assert hook(tmp_path, session, "python3 deadline.py start 0s", "deadline: 0") == Run(0, "", "")
	assert not (tmp_path / "wind-down").exists()


def test_an_unknown_command_prints_usage(tmp_path: Path) -> None:
	run = deadline(tmp_path, "wind")

	assert run.code == 2
	assert run.err.startswith("usage:")


def no_wind_down(temp: Path) -> None:
	pass


def in_progress(temp: Path) -> None:
	started(temp, "1h")


def reported_not_yet(temp: Path) -> None:
	started(temp, "1h")
	stopped(temp, "not-yet")


def reported_safe(temp: Path) -> None:
	started(temp, "1h")
	stopped(temp, "safe")


SUMMARY = "This session ran /wind-down"
SILENT = Run(0, "", "")


class Compaction(NamedTuple):
	wind_down: Callable[[Path], None]
	trigger: str
	instructions: str | None
	code: int
	out: str
	err: str


@pytest.mark.parametrize(
	"case",
	[
		Compaction(no_wind_down, "manual", None, 0, "", ""),
		Compaction(in_progress, "manual", None, 2, "", "wind-down in progress"),
		Compaction(in_progress, "manual", "anyway", 0, "", ""),
		Compaction(in_progress, "auto", None, 0, "", ""),
		Compaction(reported_not_yet, "manual", None, 2, "", "wind-down reported NOT YET"),
		Compaction(
			reported_not_yet, "manual", "keep the tests", 2, "", "wind-down reported NOT YET"
		),
		Compaction(reported_not_yet, "manual", "Anyway, keep the tests", 0, "", ""),
		Compaction(reported_not_yet, "auto", None, 0, "", ""),
		Compaction(reported_safe, "manual", None, 0, SUMMARY, ""),
		Compaction(reported_safe, "manual", "keep the tests", 0, SUMMARY, ""),
		Compaction(reported_safe, "auto", None, 0, SUMMARY, ""),
	],
	ids=lambda case: f"{case.wind_down.__name__}-{case.trigger}-{case.instructions}",
)
def test_a_compaction_is_blocked_until_safe_to_exit_and_then_focused(
	tmp_path: Path, case: Compaction
) -> None:
	case.wind_down(tmp_path)

	run = compaction(tmp_path, "PreCompact", case.trigger, case.instructions)

	assert run.code == case.code
	assert run.out.startswith(case.out)
	assert run.err.startswith(case.err)
	assert bool(run.out) == bool(case.out)
	assert bool(run.err) == bool(case.err)


def test_a_finished_compaction_forgets_the_report(tmp_path: Path) -> None:
	reported_safe(tmp_path)

	compaction(tmp_path, "PostCompact", "manual", None)

	assert compaction(tmp_path, "PreCompact", "manual", None) == SILENT
	assert not state_file(tmp_path).exists()


def test_a_compaction_during_the_wind_down_keeps_the_guard(tmp_path: Path) -> None:
	in_progress(tmp_path)

	compaction(tmp_path, "PostCompact", "auto", None)

	assert compaction(tmp_path, "PreCompact", "manual", None).code == 2


def test_a_compaction_reads_only_its_own_session(tmp_path: Path) -> None:
	started(tmp_path, "1h", OTHER_SESSION)
	stopped(tmp_path, "not-yet", OTHER_SESSION)

	assert compaction(tmp_path, "PreCompact", "manual", None) == SILENT


def prompted(temp: Path, prompt: str = "one more thing", session: str = SESSION) -> Run:
	return deadline(
		temp,
		"hook",
		stdin=json.dumps(
			{
				"session_id": session,
				"hook_event_name": "UserPromptSubmit",
				"prompt": prompt,
			}
		),
	)


def test_an_automatic_compaction_keeps_a_not_yet_guard(tmp_path: Path) -> None:
	reported_not_yet(tmp_path)

	compaction(tmp_path, "PostCompact", "auto", None)

	assert compaction(tmp_path, "PreCompact", "manual", None).code == 2


@pytest.mark.parametrize("report", [reported_safe, reported_not_yet])
def test_the_next_prompt_ends_the_report(tmp_path: Path, report: Callable[[Path], None]) -> None:
	report(tmp_path)

	assert prompted(tmp_path) == SILENT
	assert compaction(tmp_path, "PreCompact", "manual", None) == SILENT
	assert compaction(tmp_path, "PreCompact", "auto", None) == SILENT


def test_a_prompt_during_the_wind_down_keeps_the_guard(tmp_path: Path) -> None:
	in_progress(tmp_path)

	prompted(tmp_path)

	assert compaction(tmp_path, "PreCompact", "manual", None).code == 2


@pytest.mark.parametrize(
	"stale", ["in-progress 1000 waiting", "reported not-yet 1000", "reported safe 1000"]
)
def test_a_stale_wind_down_neither_blocks_nor_focuses(tmp_path: Path, stale: str) -> None:
	state_file(tmp_path).parent.mkdir(parents=True)
	state_file(tmp_path).write_text(stale)

	assert compaction(tmp_path, "PreCompact", "manual", None) == SILENT
	assert not state_file(tmp_path).exists()


def test_a_compact_prompt_keeps_the_report(tmp_path: Path) -> None:
	reported_safe(tmp_path)

	prompted(tmp_path, "/compact keep the tests")

	assert compaction(tmp_path, "PreCompact", "manual", None).out.startswith(SUMMARY)
