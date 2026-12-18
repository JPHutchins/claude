"""The wind-down deadline and compaction guard, kept by the plugin's hooks.

A sandboxed shell and the hooks see different temp directories, so ``start`` and ``stop`` only
print. The skill's ``PostToolUse`` hook keeps each session's wind-down from what it reads of their
output, and the plugin's ``PreCompact`` and ``PostCompact`` hooks read it. A report stays current
until the user's next prompt, and nothing outlives ``STALE_AFTER``, since a resumed session has the
plugin's hooks but not the skill's.
"""

import json
import re
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import gettempdir
from typing import Final, NamedTuple, assert_never

NUDGE: Final = (
	"Wind-down deadline passed; the user is waiting to exit. Remaining steps are triaged by"
	" what loses context if skipped, then the report."
)
SUMMARY: Final = (
	"This session ran /wind-down and is durable outside this transcript. Keep its final report"
	" verbatim (bullets, resume line, status) and where each piece of context lives; drop the work"
	" history."
)
IN_PROGRESS: Final = "wind-down in progress: /compact after its report, or run /compact anyway"
NOT_YET: Final = "wind-down reported NOT YET: /compact after SAFE TO EXIT, or run /compact anyway"
OVERRIDE: Final = re.compile(r"\banyway\b", re.IGNORECASE)
STALE_AFTER: Final = timedelta(hours=1)
DEFAULT_BUDGET: Final = timedelta(minutes=5)
UNIT_SECONDS: Final = {"s": 1, "m": 60, "h": 3600, "": 60}
DURATION: Final = re.compile(r"(\d+)([smh]?)")
DEADLINE_LINE: Final = re.compile(r"^deadline: (\d+)$", re.MULTILINE)
STATUS_LINE: Final = re.compile(r"^status: (safe|not-yet)$", re.MULTILINE)
SESSION_ID: Final = re.compile(r"[A-Za-z0-9-]+")


class InProgress(NamedTuple):
	deadline: int
	nudged: bool


class Reported(NamedTuple):
	safe: bool
	at: int


WindDown = InProgress | Reported


class Started(NamedTuple):
	deadline: int


class Stopped(NamedTuple):
	safe: bool


class Ticked(NamedTuple):
	pass


class Prompted(NamedTuple):
	pass


class Compacting(NamedTuple):
	manual: bool
	overridden: bool


class Compacted(NamedTuple):
	pass


Event = Started | Stopped | Ticked | Prompted | Compacting | Compacted


class Hook(NamedTuple):
	session: str
	event: Event


class Silent(NamedTuple):
	pass


class Context(NamedTuple):
	text: str


class Instructions(NamedTuple):
	text: str


class Block(NamedTuple):
	reason: str


Reaction = Silent | Context | Instructions | Block


def main(argv: list[str]) -> int:
	match argv:
		case ["start"] | ["start", _]:
			return start(parse_duration("".join(argv[1:])), int(time.time()))
		case ["stop", "safe" | "not-yet" as status]:
			print(f"status: {status}")
			return 0
		case ["hook"]:
			return emit(hook(event(json.load(sys.stdin)), state_directory(), int(time.time())))
		case _:
			print("usage: deadline.py start [DURATION] | stop safe|not-yet | hook", file=sys.stderr)
			return 2


def start(budget: timedelta | None, now: int) -> int:
	match budget:
		case timedelta():
			print(schedule(now + int(budget.total_seconds()), children(budget)))
			return 0
		case None:
			print("wind-down: expected a duration like 90s, 5m or 1h", file=sys.stderr)
			return 2


def schedule(deadline: int, children_budget: str) -> str:
	return "\n".join(
		(
			f"deadline: {deadline}",
			f"cron: {cron(datetime.fromtimestamp(deadline + 59))}",
			f"prompt: {NUDGE}",
			f"children: {children_budget}",
		)
	)


def hook(received: Hook | None, directory: Path, now: int) -> Reaction:
	match received:
		case Hook(session, event):
			return record(directory / session, load(directory / session), event, now)
		case None:
			return Silent()


def record(file: Path, before: WindDown | None, event: Event, now: int) -> Reaction:
	match transition(event, current(before, now), now):
		case (after, reaction) if after == before:
			return reaction
		case (after, reaction):
			save(file, after)
			return reaction


def transition(
	event: Event, wind_down: WindDown | None, now: int
) -> tuple[WindDown | None, Reaction]:
	match event:
		case Started(deadline):
			return InProgress(deadline, nudged=False), Silent()
		case Stopped(safe):
			return Reported(safe, now), Silent()
		case Ticked():
			return tick(wind_down, now)
		case Prompted():
			match wind_down:
				case Reported():
					return None, Silent()
				case _:
					return wind_down, Silent()
		case Compacting(manual, overridden):
			return wind_down, guard(wind_down, blockable=manual and not overridden)
		case Compacted():
			match wind_down:
				case Reported(safe=True):
					return None, Silent()
				case _:
					return wind_down, Silent()
		case _:
			assert_never(event)


def current(wind_down: WindDown | None, now: int) -> WindDown | None:
	"""The session's wind-down, unless it went stale.

	>>> hour = int(STALE_AFTER.total_seconds())
	>>> [current(InProgress(deadline=0, nudged=True), now) for now in (hour, hour + 1)]
	[InProgress(deadline=0, nudged=True), None]
	>>> [current(Reported(safe=True, at=0), now) for now in (hour, hour + 1)]
	[Reported(safe=True, at=0), None]
	"""
	match wind_down:
		case InProgress(since) | Reported(_, since) if now > since + STALE_AFTER.total_seconds():
			return None
		case _:
			return wind_down


def tick(wind_down: WindDown | None, now: int) -> tuple[WindDown | None, Reaction]:
	match wind_down:
		case InProgress(deadline, nudged=False) if now >= deadline:
			return InProgress(deadline, nudged=True), Context(NUDGE)
		case _:
			return wind_down, Silent()


def guard(wind_down: WindDown | None, *, blockable: bool) -> Reaction:
	"""What a compaction gets from the session's wind-down.

	>>> wind_downs = (None, InProgress(0, nudged=True), Reported(False, 0), Reported(True, 0))
	>>> [type(guard(wind_down, blockable=True)).__name__ for wind_down in wind_downs]
	['Silent', 'Block', 'Block', 'Instructions']
	>>> [type(guard(wind_down, blockable=False)).__name__ for wind_down in wind_downs]
	['Silent', 'Silent', 'Silent', 'Instructions']
	"""
	match wind_down:
		case InProgress() if blockable:
			return Block(IN_PROGRESS)
		case Reported(safe=False) if blockable:
			return Block(NOT_YET)
		case Reported(safe=True):
			return Instructions(SUMMARY)
		case _:
			return Silent()


def event(hook_input: object) -> Hook | None:
	match hook_input:
		case {"session_id": str(session)} if not SESSION_ID.fullmatch(session):
			return None
		case {
			"session_id": str(session),
			"tool_name": "Bash",
			"tool_input": {"command": str(command)},
			"tool_response": {"stdout": str(stdout)},
		} if "deadline.py" in command and (script_event := printed(stdout)):
			return Hook(session, script_event)
		case {
			"session_id": str(session),
			"hook_event_name": "PreCompact",
			"trigger": str(trigger),
			"custom_instructions": str(instructions),
		}:
			return Hook(
				session, Compacting(trigger == "manual", bool(OVERRIDE.search(instructions)))
			)
		case {"session_id": str(session), "hook_event_name": "PreCompact", "trigger": str(trigger)}:
			return Hook(session, Compacting(trigger == "manual", overridden=False))
		case {
			"session_id": str(session),
			"hook_event_name": "UserPromptSubmit",
			"prompt": str(prompt),
		} if not prompt.lstrip().startswith("/compact"):
			return Hook(session, Prompted())
		case {"session_id": str(session), "hook_event_name": "PostCompact"}:
			return Hook(session, Compacted())
		case {"session_id": str(session), "hook_event_name": "PostToolUse"}:
			return Hook(session, Ticked())
		case _:
			return None


def printed(stdout: str) -> Started | Stopped | None:
	r"""What ``start`` or ``stop`` printed, as the hook reads it.

	>>> printed("deadline: 1797532354\ncron: 13 9 18 12 *"), printed("status: not-yet")
	(Started(deadline=1797532354), Stopped(safe=False))
	>>> printed("deadline: none") is None
	True
	"""
	return (
		Stopped(status[1] == "safe")
		if (status := STATUS_LINE.search(stdout))
		else Started(int(line[1]))
		if (line := DEADLINE_LINE.search(stdout))
		else None
	)


def emit(reaction: Reaction) -> int:
	match reaction:
		case Silent():
			return 0
		case Context(text):
			print(
				json.dumps(
					{
						"hookSpecificOutput": {
							"hookEventName": "PostToolUse",
							"additionalContext": text,
						}
					}
				)
			)
			return 0
		case Instructions(text):
			print(text)
			return 0
		case Block(reason):
			print(reason, file=sys.stderr)
			return 2
		case _:
			assert_never(reaction)


def parse_duration(text: str) -> timedelta | None:
	"""Seconds, minutes or hours, bare numbers in minutes.

	>>> [parse_duration(text).total_seconds() for text in ("90s", "5m", "5", "1h", "")]
	[90.0, 300.0, 300.0, 3600.0, 300.0]
	>>> [parse_duration(text) for text in ("5x", "m", "5ms", "-5m", "1.5h", "5 m")]
	[None, None, None, None, None, None]
	"""
	return (
		DEFAULT_BUDGET
		if not text
		else None
		if (match := DURATION.fullmatch(text)) is None
		else timedelta(seconds=int(match[1]) * UNIT_SECONDS[match[2]])
	)


def children(budget: timedelta) -> str:
	"""The duration a child is given, leaving a fifth of the budget to land its report.

	>>> [children(timedelta(minutes=minutes)) for minutes in (15, 3, 0)]
	['720s', '144s', '0s']
	"""
	return f"{int(budget.total_seconds()) * 4 // 5}s"


def cron(moment: datetime) -> str:
	"""A one-shot cron expression for the minute of ``moment``.

	>>> cron(datetime(2026, 3, 7, 9, 5, 42))
	'5 9 7 3 *'
	"""
	return f"{moment.minute} {moment.hour} {moment.day} {moment.month} *"


def load(file: Path) -> WindDown | None:
	return parse(file.read_text()) if file.is_file() else None


def save(file: Path, wind_down: WindDown | None) -> None:
	match wind_down:
		case None:
			file.unlink(missing_ok=True)
		case _:
			file.parent.mkdir(parents=True, exist_ok=True)
			file.write_text(render(wind_down))


def render(wind_down: WindDown) -> str:
	match wind_down:
		case InProgress(deadline, nudged):
			return f"in-progress {deadline} {'nudged' if nudged else 'waiting'}"
		case Reported(safe, at):
			return f"reported {'safe' if safe else 'not-yet'} {at}"
		case _:
			assert_never(wind_down)


def parse(text: str) -> WindDown | None:
	"""A session's wind-down as ``render`` wrote it.

	>>> wind_downs = (InProgress(1797532354, nudged=False), InProgress(0, nudged=True))
	>>> [parse(render(wind_down)) for wind_down in (*wind_downs, Reported(False, 1797532354))]
	[InProgress(deadline=1797532354, nudged=False), InProgress(deadline=0, nudged=True), Reported(safe=False, at=1797532354)]
	>>> parse("1797532354"), parse("in-progress soon waiting"), parse("reported safe")
	(None, None, None)
	"""
	match text.split():
		case ["in-progress", deadline, "waiting" | "nudged" as nudged] if deadline.isdigit():
			return InProgress(int(deadline), nudged == "nudged")
		case ["reported", "safe" | "not-yet" as status, at] if at.isdigit():
			return Reported(status == "safe", int(at))
		case _:
			return None


def state_directory() -> Path:
	return Path(gettempdir()) / "wind-down"


if __name__ == "__main__":
	sys.exit(main(sys.argv[1:]))
