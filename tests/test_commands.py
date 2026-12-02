"""End-to-end tests for every CairnCast subcommand and its output contract."""

from __future__ import annotations

import json

import pytest

SUBCOMMANDS = ("add", "list", "show", "rate", "delete")


def test_top_level_help_lists_every_subcommand(run):
    result = run("--help")
    assert result.code == 0
    for name in SUBCOMMANDS:
        assert name in result.stdout
    assert "exit codes" in result.stdout


def test_bare_invocation_prints_help_and_exits_zero(run):
    result = run()
    assert result.code == 0
    assert "usage: cairncast" in result.stdout


def test_version_flag(run):
    result = run("--version")
    assert result.code == 0
    assert result.stdout.strip() == "cairncast 1.0.0"


def test_unknown_subcommand_is_a_usage_error(run):
    result = run("frobnicate")
    assert result.code == 2
    assert "invalid choice" in result.stderr
    assert "Traceback" not in result.stderr
    assert result.stdout == ""


@pytest.mark.parametrize("subcommand", SUBCOMMANDS)
def test_each_subcommand_help_names_its_job_and_an_example(run, subcommand):
    result = run(subcommand, "--help")
    assert result.code == 0
    assert "cairncast " + subcommand in result.stdout
    assert "example" in result.stdout.lower()


def test_add_through_prompts_saves_every_field(run, log_file):
    answers = "Balanced arch\n9\nStacked at slack water\n12\n18\nnw\n"
    result = run("add", stdin=answers)
    assert result.code == 0
    assert result.stdout.startswith("saved build #1: Balanced arch")
    assert "12 km/h NW" in result.stdout
    assert "gust 18" in result.stdout

    document = json.loads(log_file.read_text(encoding="utf-8"))
    assert document["version"] == 1
    assert document["next_id"] == 2
    (build,) = document["builds"]
    assert build["id"] == 1
    assert build["name"] == "Balanced arch"
    assert build["stones"] == 9
    assert build["notes"] == "Stacked at slack water"
    assert build["wind_speed_kmh"] == 12
    assert build["wind_gust_kmh"] == 18
    assert build["wind_direction"] == "NW"
    assert build["rating"] is None
    assert build["created_at"].count("T") == 1


def test_add_through_flags_needs_no_stdin(add_build, log_file):
    result = add_build(
        "Sea stack sentinel", stones=6, notes="two contact points", wind="22", gust="31", direction="sw"
    )
    assert result.code == 0
    assert "saved build #1: Sea stack sentinel" in result.stdout
    assert "22 km/h SW, gust 31" in result.stdout
    build = json.loads(log_file.read_text(encoding="utf-8"))["builds"][0]
    assert build["wind_direction"] == "SW"


def test_blank_name_is_rejected_and_reprompted(run, log_file):
    answers = "\n   \nTower of three\n3\n\n5\n\n\n"
    result = run("add", stdin=answers)
    assert result.code == 0
    assert "name must not be blank" in result.stderr
    build = json.loads(log_file.read_text(encoding="utf-8"))["builds"][0]
    assert build["name"] == "Tower of three"


def test_stone_count_must_be_a_whole_number_of_one_or_more(run, log_file):
    answers = "Cairn\nmany\n0\n4\n\n5\n\n\n"
    result = run("add", stdin=answers)
    assert result.code == 0
    assert result.stderr.count("stones must be a whole number of 1 or more") == 2
    build = json.loads(log_file.read_text(encoding="utf-8"))["builds"][0]
    assert build["stones"] == 4


def test_gust_must_be_at_least_the_sustained_speed(run, log_file):
    answers = "Windward stack\n4\n\n10\n5\n18\nNE\n"
    result = run("add", stdin=answers)
    assert result.code == 0
    assert "gust must be at least the sustained wind speed (10 km/h)" in result.stderr
    build = json.loads(log_file.read_text(encoding="utf-8"))["builds"][0]
    assert build["wind_gust_kmh"] == 18


def test_direction_defaults_to_calm_on_a_bare_enter(run, log_file):
    answers = "Still air stack\n5\n\n0\n\n\n"
    result = run("add", stdin=answers)
    assert result.code == 0
    assert "wind calm" in result.stdout
    build = json.loads(log_file.read_text(encoding="utf-8"))["builds"][0]
    assert build["wind_direction"] == "calm"
    assert build["wind_gust_kmh"] is None


def test_invalid_flag_value_fails_without_writing_anything(run, log_file):
    result = run(
        "add", "--name", "Bad gust", "--stones", "3", "--notes", "", "--wind", "10",
        "--gust", "5", "--direction", "NW",
    )
    assert result.code == 1
    assert "gust must be at least the sustained wind speed" in result.stderr
    assert result.stdout == ""
    assert "Traceback" not in result.stderr
    assert not log_file.exists()


def test_closed_stdin_on_a_prompt_is_a_clean_error(run, log_file):
    result = run("add", "--stones", "3")
    assert result.code == 1
    assert "no answer for name" in result.stderr
    assert "Traceback" not in result.stderr
    assert not log_file.exists()


def test_list_empty_state(run, log_file):
    result = run("list")
    assert result.code == 0
    assert result.stdout.strip() == "no builds yet - log your first one with `cairncast add`"
    assert not log_file.exists(), "reading an empty log must not create the file"


def test_list_prints_newest_first_with_aligned_columns(run, add_build):
    add_build("Balanced arch", stones=9, wind="12", gust="18", direction="NW")
    add_build("Chalk spine", stones=5, wind="0", direction="calm")
    add_build("One-stone study", stones=1, wind="31", gust="44", direction="N")

    result = run("list")
    assert result.code == 0
    lines = result.stdout.splitlines()
    header, rule = lines[0], lines[1]
    assert header.split() == ["id", "name", "stones", "wind", "rating", "date"]
    assert set(rule) <= {"-", " "}
    assert len(rule) == len(header)

    rows = lines[2:5]
    assert [row.split()[0] for row in rows] == ["3", "2", "1"]
    wind_start = header.index("wind")
    for row, expected_wind in zip(rows, ["31 km/h N, gust 44", "calm", "12 km/h NW, gust 18"]):
        assert row[wind_start:].startswith(expected_wind), row


def test_list_footer_counts_rated_builds_and_shows_em_dash(run, add_build):
    add_build("Balanced arch", wind="12", direction="NW")
    add_build("Chalk spine", wind="0", direction="calm")
    add_build("Slate triangle", wind="8", direction="SE")
    run("rate", "1", "3")
    run("rate", "2", "5")

    result = run("list")
    assert result.code == 0
    assert "2 of 3 builds rated, mean stability 4.0" in result.stdout
    unrated_row = [line for line in result.stdout.splitlines() if line.startswith("   3")][0]
    assert "\u2014" in unrated_row


def test_list_footer_when_nothing_is_rated(run, add_build):
    add_build("Balanced arch")
    result = run("list")
    assert "no builds rated yet" in result.stdout


def test_show_prints_every_field(run, add_build):
    add_build("Balanced arch")
    add_build(
        "Sea stack sentinel", stones=6, notes="two contact points", wind="22", gust="31", direction="SW"
    )

    result = run("show", "2")
    assert result.code == 0
    labels = [line.split(" ", 1)[0] for line in result.stdout.splitlines()[2:]]
    assert labels == ["id", "name", "stones", "notes", "wind", "gust", "direction", "rating", "created"]
    assert "Sea stack sentinel" in result.stdout
    assert "22 km/h" in result.stdout
    assert "31 km/h" in result.stdout
    assert "SW" in result.stdout
    assert "\u2014" in result.stdout  # unrated


def test_show_unknown_id_reports_and_exits_one(run, add_build):
    add_build("Balanced arch")
    result = run("show", "9")
    assert result.code == 1
    assert result.stderr.strip() == "error: no build #9"
    assert result.stdout == ""


def test_rate_sets_then_reports_the_change(run, add_build):
    add_build("Balanced arch")
    add_build("Chalk spine")

    first = run("rate", "2", "4")
    assert first.code == 0
    assert first.stdout.strip() == "build #2 rated 4/5"

    second = run("rate", "2", "2")
    assert second.code == 0
    assert second.stdout.strip() == "build #2 rated 2/5 (4 \u2192 2)"

    lines = run("list").stdout.splitlines()
    header = lines[0]
    rated_row = next(line for line in lines[2:] if line[:4].strip() == "2")
    rating_field = header.index("rating")
    assert rated_row[rating_field : rating_field + len("rating")].strip() == "2"


def test_rate_to_the_same_score_reports_no_change(run, add_build):
    add_build("Balanced arch")
    run("rate", "1", "4")
    again = run("rate", "1", "4")
    assert again.code == 0
    assert again.stdout.strip() == "build #1 already rated 4/5 - nothing changed"


@pytest.mark.parametrize("score", ["6", "0", "good", "-1"])
def test_rate_rejects_anything_outside_one_to_five(run, add_build, score):
    add_build("Balanced arch")
    result = run("rate", "1", score)
    assert result.code == 1
    assert "rating must be a whole number from 1 to 5" in result.stderr
    assert result.stdout == ""
    assert "Traceback" not in result.stderr
    listing = run("list")
    assert "\u2014" in listing.stdout  # nothing was stored


def test_rate_unknown_id_reports_and_exits_one(run, add_build):
    add_build("Balanced arch")
    result = run("rate", "9", "3")
    assert result.code == 1
    assert result.stderr.strip() == "error: no build #9"


def test_delete_after_confirming_yes(run, add_build):
    for name in ("One", "Two", "Three"):
        add_build(name)
    result = run("delete", "3", stdin="y\n")
    assert result.code == 0
    assert result.stdout.strip() == "deleted build #3: Three"
    assert "Three" not in run("list").stdout


def test_delete_cancelled_keeps_the_build(run, add_build, log_file):
    add_build("Balanced arch")
    result = run("delete", "1", stdin="n\n")
    assert result.code == 0
    assert "cancelled" in result.stdout
    document = json.loads(log_file.read_text(encoding="utf-8"))
    assert [build["id"] for build in document["builds"]] == [1]


def test_delete_with_yes_skips_the_prompt(run, add_build):
    add_build("Balanced arch")
    result = run("delete", "1", "--yes")
    assert result.code == 0
    assert "?" not in result.stdout
    assert result.stdout.strip() == "deleted build #1: Balanced arch"


def test_delete_without_confirmation_on_closed_stdin_fails_cleanly(run, add_build, log_file):
    add_build("Balanced arch")
    result = run("delete", "1")
    assert result.code == 1
    assert "--yes" in result.stderr
    assert "Traceback" not in result.stderr
    assert json.loads(log_file.read_text(encoding="utf-8"))["builds"]


def test_delete_unknown_id(run, add_build):
    add_build("Balanced arch")
    result = run("delete", "9", "--yes")
    assert result.code == 1
    assert result.stderr.strip() == "error: no build #9"


def test_ids_keep_increasing_after_a_deletion(add_build, run, log_file):
    add_build("One")
    add_build("Two")
    add_build("Three")
    run("delete", "2", "--yes")
    result = add_build("Four")
    assert "saved build #4: Four" in result.stdout
    document = json.loads(log_file.read_text(encoding="utf-8"))
    assert [build["id"] for build in document["builds"]] == [1, 3, 4]


def test_list_output_has_no_ansi_escapes(run, add_build):
    add_build("Balanced arch")
    add_build("Chalk spine")
    result = run("list")
    assert "\x1b" not in result.stdout
    assert "\x1b" not in result.stderr


def test_user_errors_never_land_on_stdout(run, add_build):
    add_build("Balanced arch")
    for args in (("show", "42"), ("rate", "42", "3"), ("delete", "42", "--yes")):
        result = run(*args)
        assert result.code == 1
        assert result.stdout == ""
        assert result.stderr.startswith("error:")
