"""Tests for the JSON log: first run, atomic writes, and corrupt-file recovery."""

from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

from conftest import PROJECT_ROOT, TOOL


def test_missing_file_is_an_empty_log_and_is_not_created(run, log_file):
    result = run("list")
    assert result.code == 0
    assert "no builds yet" in result.stdout
    assert not log_file.exists()
    assert not log_file.parent.exists()


def test_saved_log_is_readable_json_with_every_field(run, add_build, log_file):
    add_build("Balanced arch", stones=9, notes="slack water", wind="12", gust="18", direction="NW")
    document = json.loads(log_file.read_text(encoding="utf-8"))
    assert set(document) == {"version", "next_id", "builds"}
    build = document["builds"][0]
    assert set(build) == {
        "id",
        "name",
        "stones",
        "notes",
        "wind_speed_kmh",
        "wind_gust_kmh",
        "wind_direction",
        "rating",
        "created_at",
    }
    assert build["created_at"][:4].isdigit()


def test_writes_leave_no_temporary_files_behind(run, add_build, home):
    add_build("Balanced arch")
    run("rate", "1", "4")
    run("delete", "1", "--yes")
    add_build("Chalk spine")
    assert sorted(entry.name for entry in home.iterdir()) == ["builds.json"]


@pytest.mark.parametrize(
    "payload",
    [
        '{"version": 1, "builds": [',
        "not json at all",
        "",
        "[]",
        '{"version": 1}',
        '{"version": 1, "builds": [{"id": 1, "name": "x"}]}',
        '{"version": 99, "builds": []}',
    ],
)
def test_broken_log_names_the_full_path_and_hints_at_recovery(run, log_file, write_document, payload):
    write_document(payload)
    result = run("list")
    assert result.code == 1
    assert str(log_file) in result.stderr
    assert "mv '" + str(log_file) + "'" in result.stderr
    assert "Traceback" not in result.stderr
    assert result.stdout == ""


def test_broken_log_blocks_writes_instead_of_overwriting_it(run, log_file, write_document):
    write_document("{ this is not json")
    result = run(
        "add", "--name", "Would be lost", "--stones", "3", "--notes", "", "--wind", "4",
        "--gust", "", "--direction", "calm",
    )
    assert result.code == 1
    assert log_file.read_text(encoding="utf-8") == "{ this is not json"


def test_a_hand_edited_next_id_is_repaired(run, log_file, write_document):
    write_document(
        {
            "version": 1,
            "next_id": 1,
            "builds": [
                {
                    "id": 4,
                    "name": "Hand written",
                    "stones": 3,
                    "notes": "",
                    "wind_speed_kmh": 5,
                    "wind_gust_kmh": None,
                    "wind_direction": "calm",
                    "rating": None,
                    "created_at": "2024-05-01T09:00:00+00:00",
                }
            ],
        }
    )
    result = run(
        "add", "--name", "After the edit", "--stones", "2", "--notes", "", "--wind", "0",
        "--gust", "", "--direction", "calm",
    )
    assert result.code == 0
    assert "saved build #5: After the edit" in result.stdout
    document = json.loads(log_file.read_text(encoding="utf-8"))
    assert [build["id"] for build in document["builds"]] == [4, 5]
    assert document["next_id"] == 6


def test_data_survives_a_new_process(home):
    env = os.environ.copy()
    env["CAIRNCAST_HOME"] = str(home)
    first = subprocess.run(
        [
            sys.executable, str(TOOL), "add", "--name", "Persisted stack", "--stones", "4",
            "--notes", "", "--wind", "7", "--gust", "", "--direction", "NE",
        ],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
    )
    assert first.returncode == 0
    second = subprocess.run(
        [sys.executable, str(TOOL), "show", "1"],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
    )
    assert second.returncode == 0
    assert "Persisted stack" in second.stdout
    assert "7 km/h" in second.stdout
    assert "NE" in second.stdout


def test_seed_script_fills_the_log_once(home, run):
    env = os.environ.copy()
    env["CAIRNCAST_HOME"] = str(home)

    def seed() -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "seed.py")],
            capture_output=True,
            text=True,
            env=env,
            cwd=str(PROJECT_ROOT),
            timeout=60,
        )

    first = seed()
    assert first.returncode == 0
    assert "seeded 5 example builds" in first.stdout

    listing = run("list")
    assert listing.code == 0
    lines = listing.stdout.splitlines()
    assert len(lines) == 9  # header, rule, five rows, blank, footer
    assert "4 of 5 builds rated" in listing.stdout

    second = seed()
    assert second.returncode == 0
    assert "nothing seeded" in second.stdout
    assert len(run("list").stdout.splitlines()) == 9


def test_log_path_override_and_default(monkeypatch, tmp_path):
    sys.path.insert(0, str(PROJECT_ROOT))
    try:
        import cairncast
    finally:
        sys.path.pop(0)

    monkeypatch.setenv("CAIRNCAST_HOME", str(tmp_path / "elsewhere"))
    assert cairncast.log_path() == tmp_path / "elsewhere" / "builds.json"

    monkeypatch.delenv("CAIRNCAST_HOME")
    monkeypatch.setenv("HOME", str(tmp_path))
    assert cairncast.log_path() == tmp_path / ".cairncast" / "builds.json"
