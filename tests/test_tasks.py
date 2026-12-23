import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


def planned(task: str, path: str) -> str:
	return subprocess.run(
		(sys.executable, "-m", "camas", "--dry-run", "--paths", path, task),
		cwd=ROOT,
		capture_output=True,
		text=True,
		check=True,
	).stdout


@pytest.mark.parametrize(
	("task", "path"),
	[
		("lint", "tools"),
		("format_check", "tools"),
		("prettier_check", "plugins"),
		("lint", "tasks.py"),
		("lint", "pyproject.toml"),
		("prettier_check", ".mcp.json"),
	],
)
def test_a_changed_path_reaches_the_tool_that_reads_it(task: str, path: str) -> None:
	assert planned(task, path).rstrip().endswith(f" {path}")


@pytest.mark.parametrize("task", ["lint", "lint_fix", "format", "format_check"])
def test_ruff_never_gets_a_json_file(task: str) -> None:
	assert "ruff" not in planned(task, ".mcp.json")
