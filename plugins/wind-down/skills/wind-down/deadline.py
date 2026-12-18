"""The wind-down deadline, nudged once by the skill's ``PostToolUse`` hook after it passes.

A sandboxed shell and the hook see different temp directories, so ``start`` and ``stop`` only
print, and the hook keeps the deadline from what it reads of their output.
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
DEFAULT_BUDGET: Final = timedelta(minutes=5)
UNIT_SECONDS: Final = {"s": 1, "m": 60, "h": 3600, "": 60}
DURATION: Final = re.compile(r"(\d+)([smh]?)")
DEADLINE_LINE: Final = re.compile(r"^deadline: (\d+|none)$", re.MULTILINE)
SESSION_ID: Final = re.compile(r"[A-Za-z0-9-]+")


class Started(NamedTuple):
	session: str
	deadline: int


class Stopped(NamedTuple):
	session: str


class Ticked(NamedTuple):
	session: str


class Ignored(NamedTuple):
	pass


Event = Started | Stopped | Ticked | Ignored


def main(argv: list[str]) -> int:
	match argv:
		case ["start"] | ["start", _]:
			return start(parse_duration("".join(argv[1:])), int(time.time()))
		case ["stop"]:
			print("deadline: none")
			return 0
		case ["hook"]:
			print(react(event(json.load(sys.stdin)), state_directory(), int(time.time())), end="")
			return 0
		case _:
			print("usage: deadline.py start [DURATION] | stop | hook", file=sys.stderr)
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


def event(hook_input: object) -> Event:
	match hook_input:
		case {"session_id": str(session)} if not SESSION_ID.fullmatch(session):
			return Ignored()
		case {
			"session_id": str(session),
			"tool_name": "Bash",
			"tool_input": {"command": str(command)},
			"tool_response": {"stdout": str(stdout)},
		} if "deadline.py" in command and (line := DEADLINE_LINE.search(stdout)):
			return Stopped(session) if line[1] == "none" else Started(session, int(line[1]))
		case {"session_id": str(session)}:
			return Ticked(session)
		case _:
			return Ignored()


def react(event: Event, state: Path, now: int) -> str:
	match event:
		case Started(session, deadline):
			state.mkdir(parents=True, exist_ok=True)
			(state / session).write_text(str(deadline))
			return ""
		case Stopped(session):
			(state / session).unlink(missing_ok=True)
			return ""
		case Ticked(session) if due(state / session, now):
			(state / session).unlink()
			return json.dumps(
				{"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": NUDGE}}
			)
		case Ticked() | Ignored():
			return ""
		case _:
			assert_never(event)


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


def due(deadline_file: Path, now: int) -> bool:
	return deadline_file.is_file() and now >= int(deadline_file.read_text())


def state_directory() -> Path:
	return Path(gettempdir()) / "wind-down"


if __name__ == "__main__":
	sys.exit(main(sys.argv[1:]))
