import shutil
from pathlib import Path
from typing import TYPE_CHECKING, Final

from camas import Claude, Config, Parallel, Sequential, Task

from validators.marketplace_layout import plugin_directories

if TYPE_CHECKING:
	from collections.abc import Callable


def executable(name: str) -> str:
	return shutil.which(name) or name


def folders_and(*suffixes: str) -> Callable[[tuple[str, ...]], tuple[str, ...]]:
	"""Scope a task to the changed files it can read, and to folders, which may hold some.

	>>> folders_and(".py", "pyproject.toml")(("a.py", "a.json", "tools", "tools/pyproject.toml"))
	('a.py', 'tools', 'tools/pyproject.toml')
	>>> folders_and(".py")(("a.json",))
	()
	>>> folders_and(".py")(())
	('.',)
	"""
	return lambda changed: (
		tuple(path for path in changed if path.endswith(suffixes) or (ROOT / path).is_dir())
		if changed
		else (".",)
	)


ROOT: Final = Path(__file__).parent
RUFF_PATHS: Final = folders_and(".py", ".pyi", ".md", "pyproject.toml")
PRETTIER: Final = (executable("npx"), "--yes", "prettier@3.9.9")
PRETTIER_PATHS: Final = folders_and(".json", ".yaml", ".md")

format: Final = Task("uv run ruff format {paths}", mutates=True, paths=RUFF_PATHS)
format_check: Final = Task("uv run ruff format --check {paths}", paths=RUFF_PATHS)
prettier: Final = Task((*PRETTIER, "--write", "{paths}"), mutates=True, paths=PRETTIER_PATHS)
prettier_check: Final = Task((*PRETTIER, "--check", "{paths}"), paths=PRETTIER_PATHS)
lint: Final = Task(
	"uv run ruff check {paths}", paths=RUFF_PATHS, agent_format=("--output-format sarif", "sarif")
)
lint_fix: Final = Task("uv run ruff check --fix-only {paths}", mutates=True, paths=RUFF_PATHS)
fix: Final = Parallel(Sequential(lint_fix, format), prettier)
actionlint: Final = Task("uv run actionlint")
mypy: Final = Task("uv run mypy")
test: Final = Task("uv run pytest", agent_format=("--junitxml {report}", "junit"))
marketplace_layout: Final = Task("uv run marketplace-layout")
plugin_validate: Final = Parallel(
	Task((executable("claude"), "plugin", "validate", "{TARGET}")),
	matrix={
		"TARGET": (
			".",
			*map(str, plugin_directories(ROOT)),
		)
	},
)
verify: Final = Parallel(actionlint, mypy, test, marketplace_layout, plugin_validate)

all: Final = Sequential(fix, Parallel(lint, verify))
check: Final = Parallel(format_check, prettier_check, lint, verify)

_: Final = Config(default_task=all, github_task=check, agent=Claude(fix=fix, check=check))
