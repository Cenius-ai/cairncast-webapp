"""Shared fixtures: every test drives the real CLI in its own isolated log."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TOOL = PROJECT_ROOT / "cairncast.py"


class CliResult:
    """A finished `python3 cairncast.py ...` run."""

    def __init__(self, completed: subprocess.CompletedProcess) -> None:
        self.code = completed.returncode
        self.stdout = completed.stdout
        self.stderr = completed.stderr

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"CliResult(code={self.code!r}, stdout={self.stdout!r}, stderr={self.stderr!r})"


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    """A private CAIRNCAST_HOME directory for one test."""
    return tmp_path / "cairncast"


@pytest.fixture()
def log_file(home: Path) -> Path:
    return home / "builds.json"


@pytest.fixture()
def run(home: Path) -> Callable[..., CliResult]:
    def _run(*args: str, stdin: str = "") -> CliResult:
        env = os.environ.copy()
        env["CAIRNCAST_HOME"] = str(home)
        completed = subprocess.run(
            [sys.executable, str(TOOL), *args],
            input=stdin,
            capture_output=True,
            text=True,
            env=env,
            timeout=60,
        )
        return CliResult(completed)

    return _run


@pytest.fixture()
def add_build(run: Callable[..., CliResult]) -> Callable[..., CliResult]:
    """Log a build through the flag path (no prompts) and return the result."""

    def _add_build(
        name: str,
        stones: int = 5,
        notes: str = "",
        wind: str = "10",
        gust: str = "",
        direction: str = "NW",
    ) -> CliResult:
        return run(
            "add",
            "--name", name,
            "--stones", str(stones),
            "--notes", notes,
            "--wind", wind,
            "--gust", gust,
            "--direction", direction,
        )

    return _add_build


def read_document(log_file: Path) -> dict[str, Any]:
    with log_file.open(encoding="utf-8") as handle:
        return json.load(handle)


@pytest.fixture()
def write_document(log_file: Path) -> Callable[[Any], None]:
    def _write(payload: Any) -> None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        text = payload if isinstance(payload, str) else json.dumps(payload)
        log_file.write_text(text, encoding="utf-8")

    return _write
