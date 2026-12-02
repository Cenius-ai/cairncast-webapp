#!/usr/bin/env python3
"""CairnCast - a stacked-stone balance log.

Log a build, the wind that met it, and how stable it stood, then read the log
back as an aligned plain-text table. One file, standard library only.

The log is a single JSON document at ``~/.cairncast/builds.json``. Set
``CAIRNCAST_HOME`` to point at a different directory (the test suite and
``demo.sh`` use it so they never touch a real log).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional

__version__ = "1.0.0"

EXIT_OK = 0
EXIT_USER_ERROR = 1
# Exit code 2 (usage error) is produced by argparse itself - see EPILOG.

SCHEMA_VERSION = 1
DATA_FILENAME = "builds.json"
DEFAULT_HOME_DIRNAME = ".cairncast"

DIRECTION_POINTS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW", "calm")
DIRECTION_DEFAULT = "calm"
DIRECTION_PROMPT = "direction [N/NE/E/SE/S/SW/W/NW/calm] (calm): "

RATING_MIN = 1
RATING_MAX = 5
EM_DASH = "\u2014"

LIST_ID_WIDTH = 4
LIST_NAME_WIDTH = 24
LIST_STONES_WIDTH = 6
LIST_WIND_WIDTH = 26
LIST_RATING_WIDTH = 6
LIST_DATE_WIDTH = 10
DETAIL_LABEL_WIDTH = 10


class UserError(Exception):
    """A problem the user can fix: bad input, an unknown id, an unreadable log."""


class DataFileError(UserError):
    """The log file exists but cannot be trusted."""

    def __init__(self, path: Path, detail: str) -> None:
        self.path = path
        self.detail = detail
        super().__init__(f"{path} {detail}")


# --------------------------------------------------------------------------- #
# Storage
# --------------------------------------------------------------------------- #


def log_path() -> Path:
    """Return the path of the JSON log, honouring the CAIRNCAST_HOME override."""
    override = os.environ.get("CAIRNCAST_HOME", "").strip()
    base = Path(override).expanduser() if override else Path.home() / DEFAULT_HOME_DIRNAME
    return base / DATA_FILENAME


def empty_log() -> dict[str, Any]:
    return {"version": SCHEMA_VERSION, "next_id": 1, "builds": []}


def read_log(path: Path) -> dict[str, Any]:
    """Load the log. A missing file is an empty log; a broken file is an error."""
    if not path.exists():
        return empty_log()
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise DataFileError(path, f"could not be read ({exc.strerror or exc})") from exc
    if not text.strip():
        raise DataFileError(path, "is empty")
    try:
        document = json.loads(text)
    except json.JSONDecodeError as exc:
        raise DataFileError(
            path,
            f"is not valid JSON ({exc.msg} at line {exc.lineno} column {exc.colno})",
        ) from exc
    if not isinstance(document, dict):
        raise DataFileError(path, "does not contain a JSON object")
    version = document.get("version", SCHEMA_VERSION)
    if not isinstance(version, int) or isinstance(version, bool):
        raise DataFileError(path, "has no numeric 'version' field")
    if version > SCHEMA_VERSION:
        raise DataFileError(
            path,
            f"uses log format version {version}, which this copy of cairncast does not understand",
        )
    entries = document.get("builds")
    if not isinstance(entries, list):
        raise DataFileError(path, "has no 'builds' list")
    builds = [_check_build(path, index, entry) for index, entry in enumerate(entries)]

    highest_id = max((build["id"] for build in builds), default=0)
    next_id = document.get("next_id")
    if not isinstance(next_id, int) or isinstance(next_id, bool) or next_id < 1:
        next_id = highest_id + 1
    else:
        next_id = max(next_id, highest_id + 1)
    return {"version": SCHEMA_VERSION, "next_id": next_id, "builds": builds}


def _check_build(path: Path, index: int, entry: Any) -> dict[str, Any]:
    """Validate one stored build so a hand-broken file fails loudly, not mid-render."""
    where = f"build entry {index + 1}"
    if not isinstance(entry, dict):
        raise DataFileError(path, f"{where} is not a JSON object")

    build_id = entry.get("id")
    if not isinstance(build_id, int) or isinstance(build_id, bool):
        raise DataFileError(path, f"{where} has no integer 'id'")
    label = f"build #{build_id}"

    name = entry.get("name")
    if not isinstance(name, str) or not name.strip():
        raise DataFileError(path, f"{label} has no 'name'")

    stones = entry.get("stones")
    if not isinstance(stones, int) or isinstance(stones, bool) or stones < 1:
        raise DataFileError(path, f"{label} has an invalid 'stones' value")

    notes = entry.get("notes", "")
    if not isinstance(notes, str):
        raise DataFileError(path, f"{label} has an invalid 'notes' value")

    wind_speed = entry.get("wind_speed_kmh")
    if not _is_number(wind_speed) or wind_speed < 0:
        raise DataFileError(path, f"{label} has an invalid 'wind_speed_kmh' value")

    gust = entry.get("wind_gust_kmh")
    if gust is not None and (not _is_number(gust) or gust < 0):
        raise DataFileError(path, f"{label} has an invalid 'wind_gust_kmh' value")

    direction = entry.get("wind_direction")
    if direction not in DIRECTION_POINTS:
        raise DataFileError(
            path,
            f"{label} has an invalid 'wind_direction' value "
            f"(expected one of {', '.join(DIRECTION_POINTS)})",
        )

    rating = entry.get("rating")
    if rating is not None:
        if not isinstance(rating, int) or isinstance(rating, bool):
            raise DataFileError(path, f"{label} has an invalid 'rating' value")
        if not RATING_MIN <= rating <= RATING_MAX:
            raise DataFileError(
                path,
                f"{label} has a 'rating' of {rating}; ratings run from {RATING_MIN} to {RATING_MAX}",
            )

    created_at = entry.get("created_at")
    if not isinstance(created_at, str) or not created_at.strip():
        raise DataFileError(path, f"{label} has no 'created_at' timestamp")

    return {
        "id": build_id,
        "name": name,
        "stones": stones,
        "notes": notes,
        "wind_speed_kmh": wind_speed,
        "wind_gust_kmh": gust,
        "wind_direction": direction,
        "rating": rating,
        "created_at": created_at,
    }


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def write_log(path: Path, document: dict[str, Any]) -> None:
    """Write the log atomically: stage a temp file beside it, then os.replace."""
    temp_path: Optional[Path] = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        handle = tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=str(path.parent),
            prefix=".builds-",
            suffix=".tmp",
            delete=False,
        )
        temp_path = Path(handle.name)
        with handle:
            json.dump(document, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(str(temp_path), str(path))
    except OSError as exc:
        raise UserError(f"could not write the log at {path}: {exc.strerror or exc}") from exc
    finally:
        if temp_path is not None and temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass


# --------------------------------------------------------------------------- #
# Formatting
# --------------------------------------------------------------------------- #


def format_speed(value: Any) -> str:
    number = float(value)
    if number.is_integer():
        return str(int(number))
    return f"{number:g}"


def format_wind(build: dict[str, Any]) -> str:
    """Render the recorded wind as one short phrase, e.g. '12 km/h NW, gust 18'."""
    speed = format_speed(build["wind_speed_kmh"])
    direction = build["wind_direction"]
    if direction == DIRECTION_DEFAULT:
        head = "calm" if float(build["wind_speed_kmh"]) == 0 else f"calm, {speed} km/h"
    else:
        head = f"{speed} km/h {direction}"
    gust = build["wind_gust_kmh"]
    if gust is not None:
        head += f", gust {format_speed(gust)}"
    return head


def format_rating(rating: Optional[int]) -> str:
    return EM_DASH if rating is None else str(rating)


def _single_line(text: str) -> str:
    return " ".join(text.split())


def _truncate(text: str, width: int) -> str:
    if len(text) <= width:
        return text
    return text[: width - 1] + "\u2026"


def _list_row(cells: tuple[str, str, str, str, str, str]) -> str:
    build_id, name, stones, wind, rating, date = cells
    return (
        f"{build_id:>{LIST_ID_WIDTH}}  {name:<{LIST_NAME_WIDTH}}  "
        f"{stones:>{LIST_STONES_WIDTH}}  {wind:<{LIST_WIND_WIDTH}}  "
        f"{rating:>{LIST_RATING_WIDTH}}  {date:<{LIST_DATE_WIDTH}}"
    )


def list_header() -> str:
    return _list_row(("id", "name", "stones", "wind", "rating", "date"))


def list_rule() -> str:
    return _list_row(
        (
            "-" * LIST_ID_WIDTH,
            "-" * LIST_NAME_WIDTH,
            "-" * LIST_STONES_WIDTH,
            "-" * LIST_WIND_WIDTH,
            "-" * LIST_RATING_WIDTH,
            "-" * LIST_DATE_WIDTH,
        )
    )


def format_list_row(build: dict[str, Any]) -> str:
    return _list_row(
        (
            str(build["id"]),
            _truncate(_single_line(build["name"]), LIST_NAME_WIDTH),
            str(build["stones"]),
            _truncate(format_wind(build), LIST_WIND_WIDTH),
            format_rating(build["rating"]),
            build["created_at"][:10],
        )
    )


def format_rating_footer(builds: list[dict[str, Any]]) -> str:
    rated = [build["rating"] for build in builds if build["rating"] is not None]
    if not rated:
        return "no builds rated yet - rate one with `cairncast rate <id> <1-5>`"
    mean = sum(rated) / len(rated)
    return f"{len(rated)} of {len(builds)} builds rated, mean stability {mean:.1f}"


def detail_rows(build: dict[str, Any]) -> list[tuple[str, str]]:
    notes = _single_line(build["notes"]) or EM_DASH
    gust = build["wind_gust_kmh"]
    rating = build["rating"]
    return [
        ("id", str(build["id"])),
        ("name", _single_line(build["name"])),
        ("stones", str(build["stones"])),
        ("notes", notes),
        ("wind", f"{format_speed(build['wind_speed_kmh'])} km/h"),
        ("gust", EM_DASH if gust is None else f"{format_speed(gust)} km/h"),
        ("direction", build["wind_direction"]),
        ("rating", EM_DASH if rating is None else f"{rating}/{RATING_MAX}"),
        ("created", build["created_at"]),
    ]


# --------------------------------------------------------------------------- #
# Input
# --------------------------------------------------------------------------- #


def _show_prompt(prompt: str) -> None:
    """Prompts belong on stderr so `add` stdout stays pipeable."""
    print(prompt, end="", file=sys.stderr, flush=True)


def ask(prompt: str, field: str) -> str:
    _show_prompt(prompt)
    try:
        return input()
    except EOFError as exc:
        raise UserError(
            f"no answer for {field} on standard input "
            "(pass the value as a flag to run without prompts)"
        ) from exc


def complain(message: str) -> None:
    print(message, file=sys.stderr)


def parse_name(raw: str) -> str:
    return raw.strip()


def collect_name(initial: Optional[str]) -> str:
    if initial is not None:
        name = parse_name(initial)
        if not name:
            raise UserError("name must not be blank")
        return name
    while True:
        name = parse_name(ask("name: ", "name"))
        if name:
            return name
        complain("name must not be blank - type a name for the build")


def parse_stones(raw: str) -> int:
    text = raw.strip()
    try:
        stones = int(text)
    except ValueError:
        raise UserError(f"stones must be a whole number of 1 or more (got {text!r})") from None
    if stones < 1:
        raise UserError(f"stones must be a whole number of 1 or more (got {text!r})")
    return stones


def collect_stones(initial: Optional[str]) -> int:
    if initial is not None:
        return parse_stones(initial)
    while True:
        try:
            return parse_stones(ask("stones: ", "stone count"))
        except UserError as exc:
            complain(str(exc))


def collect_notes(initial: Optional[str]) -> str:
    if initial is not None:
        return _single_line(initial)
    return _single_line(ask("notes (optional): ", "notes"))


def parse_speed(raw: str, label: str) -> Any:
    text = raw.strip()
    try:
        value = float(text)
    except ValueError:
        raise UserError(f"{label} must be a number of km/h, 0 or more (got {text!r})") from None
    if not math.isfinite(value) or value < 0:
        raise UserError(f"{label} must be a number of km/h, 0 or more (got {text!r})")
    return int(value) if value.is_integer() else round(value, 1)


def parse_gust(raw: str, sustained: Any) -> Any:
    gust = parse_speed(raw, "gust")
    if gust < sustained:
        raise UserError(
            f"gust must be at least the sustained wind speed "
            f"({format_speed(sustained)} km/h), got {format_speed(gust)} km/h"
        )
    return gust


def collect_speed(initial: Optional[str]) -> Any:
    if initial is not None:
        return parse_speed(initial, "wind speed")
    while True:
        try:
            return parse_speed(ask("wind speed km/h: ", "wind speed"), "wind speed")
        except UserError as exc:
            complain(str(exc))


def collect_gust(initial: Optional[str], sustained: Any) -> Optional[Any]:
    if initial is not None:
        if not initial.strip():
            return None
        return parse_gust(initial, sustained)
    while True:
        raw = ask("gust km/h (optional): ", "gust")
        if not raw.strip():
            return None
        try:
            return parse_gust(raw, sustained)
        except UserError as exc:
            complain(str(exc))


def parse_direction(raw: str) -> str:
    text = raw.strip()
    if not text:
        return DIRECTION_DEFAULT
    for point in DIRECTION_POINTS:
        if point.lower() == text.lower():
            return point
    raise UserError(
        "direction must be one of "
        f"{', '.join(DIRECTION_POINTS[:-1])} or {DIRECTION_POINTS[-1]} (got {text!r})"
    )


def collect_direction(initial: Optional[str]) -> str:
    if initial is not None:
        return parse_direction(initial)
    while True:
        try:
            return parse_direction(ask(DIRECTION_PROMPT, "direction"))
        except UserError as exc:
            complain(str(exc))


def parse_id(raw: str) -> int:
    text = raw.strip()
    try:
        return int(text)
    except ValueError:
        raise UserError(f"build id must be a whole number (got {text!r})") from None


def parse_rating(raw: str) -> int:
    text = raw.strip()
    message = f"rating must be a whole number from {RATING_MIN} to {RATING_MAX} (got {text!r})"
    try:
        score = int(text)
    except ValueError:
        raise UserError(message) from None
    if not RATING_MIN <= score <= RATING_MAX:
        raise UserError(message)
    return score


def ask_yes_no(prompt: str) -> bool:
    _show_prompt(prompt)
    try:
        answer = input()
    except EOFError as exc:
        raise UserError(
            "no confirmation on standard input (re-run with --yes to delete without a prompt)"
        ) from exc
    return answer.strip().lower() in {"y", "yes"}


def find_build(document: dict[str, Any], build_id: int) -> dict[str, Any]:
    for build in document["builds"]:
        if build["id"] == build_id:
            return build
    raise UserError(f"no build #{build_id}")


# --------------------------------------------------------------------------- #
# Commands
# --------------------------------------------------------------------------- #


def command_add(args: argparse.Namespace) -> int:
    path = log_path()
    document = read_log(path)

    name = collect_name(args.name)
    stones = collect_stones(args.stones)
    notes = collect_notes(args.notes)
    sustained = collect_speed(args.wind)
    gust = collect_gust(args.gust, sustained)
    direction = collect_direction(args.direction)

    build = {
        "id": document["next_id"],
        "name": name,
        "stones": stones,
        "notes": notes,
        "wind_speed_kmh": sustained,
        "wind_gust_kmh": gust,
        "wind_direction": direction,
        "rating": None,
        "created_at": datetime.now().astimezone().replace(microsecond=0).isoformat(),
    }
    document["builds"].append(build)
    document["next_id"] = build["id"] + 1
    write_log(path, document)
    print(f"saved build #{build['id']}: {build['name']} - wind {format_wind(build)}")
    return EXIT_OK


def command_list(args: argparse.Namespace) -> int:
    document = read_log(log_path())
    builds = sorted(document["builds"], key=lambda build: build["id"], reverse=True)
    if not builds:
        print("no builds yet - log your first one with `cairncast add`")
        return EXIT_OK
    print(list_header())
    print(list_rule())
    for build in builds:
        print(format_list_row(build))
    print()
    print(format_rating_footer(builds))
    return EXIT_OK


def command_show(args: argparse.Namespace) -> int:
    document = read_log(log_path())
    build = find_build(document, parse_id(args.build_id))
    print(f"build #{build['id']}: {_single_line(build['name'])}")
    print()
    for label, value in detail_rows(build):
        print(f"{label:<{DETAIL_LABEL_WIDTH}} {value}")
    return EXIT_OK


def command_rate(args: argparse.Namespace) -> int:
    build_id = parse_id(args.build_id)
    score = parse_rating(args.score)
    path = log_path()
    document = read_log(path)
    build = find_build(document, build_id)

    previous = build["rating"]
    if previous == score:
        print(f"build #{build_id} already rated {score}/{RATING_MAX} - nothing changed")
        return EXIT_OK

    build["rating"] = score
    write_log(path, document)
    if previous is None:
        print(f"build #{build_id} rated {score}/{RATING_MAX}")
    else:
        print(f"build #{build_id} rated {score}/{RATING_MAX} ({previous} \u2192 {score})")
    return EXIT_OK


def command_delete(args: argparse.Namespace) -> int:
    build_id = parse_id(args.build_id)
    path = log_path()
    document = read_log(path)
    build = find_build(document, build_id)

    if not args.yes:
        label = _single_line(build["name"])
        if not ask_yes_no(f'delete build #{build_id} "{label}"? [y/N] '):
            print(f"cancelled - build #{build_id} kept")
            return EXIT_OK

    document["builds"] = [entry for entry in document["builds"] if entry["id"] != build_id]
    write_log(path, document)
    print(f"deleted build #{build_id}: {_single_line(build['name'])}")
    return EXIT_OK


# --------------------------------------------------------------------------- #
# Command line
# --------------------------------------------------------------------------- #

EPILOG = """\
exit codes:
  0  success
  1  user, validation or data error
  2  usage error

examples:
  cairncast add
  cairncast add --name 'Balanced arch' --stones 9 --wind 12 --gust 18 --direction NW
  cairncast list
  cairncast show 2
  cairncast rate 2 4
  cairncast delete 2

data file: ~/.cairncast/builds.json (set CAIRNCAST_HOME to use another directory)
"""

ADD_EPILOG = """\
example:
  cairncast add --name 'Balanced arch' --stones 9 --wind 12 --gust 18 --direction NW

Any field you leave out is asked for interactively; a bare Enter on the
direction prompt records 'calm'. To record no notes or no gust without
prompting, pass the flag with an empty value: --notes '' --gust ''.
"""

LIST_EPILOG = """\
example:
  cairncast list
"""

SHOW_EPILOG = """\
example:
  cairncast show 2
"""

RATE_EPILOG = """\
example:
  cairncast rate 2 4
"""

DELETE_EPILOG = """\
example:
  cairncast delete 2 --yes
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cairncast",
        description=(
            "CairnCast - log stacked-stone balance builds, the wind that met "
            "them and how stable they stood."
        ),
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"cairncast {__version__}")
    subparsers = parser.add_subparsers(dest="command", title="commands")

    add = subparsers.add_parser(
        "add",
        help="log a new build",
        description=(
            "Log a new build: name, stone count, notes, sustained wind, optional "
            "gust and the wind direction. Each value is validated before the next "
            "is asked, and nothing is written until every field passes."
        ),
        epilog=ADD_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    add.add_argument("--name", metavar="NAME", help="name of the stack")
    add.add_argument("--stones", metavar="N", help="stone count, a whole number of 1 or more")
    add.add_argument("--notes", metavar="TEXT", help="free-text notes about the stack (optional)")
    add.add_argument("--wind", metavar="KMH", help="sustained wind speed in km/h, 0 or more")
    add.add_argument("--gust", metavar="KMH", help="gust speed in km/h, at least the sustained speed")
    add.add_argument(
        "--direction",
        metavar="POINT",
        help=f"wind direction, one of {', '.join(DIRECTION_POINTS[:-1])} or {DIRECTION_POINTS[-1]}",
    )
    add.set_defaults(handler=command_add)

    listing = subparsers.add_parser(
        "list",
        help="show the build log newest first",
        description=(
            "Print every build newest first as an aligned table with id, name, "
            "stones, wind, rating and date columns, followed by a footer counting "
            "the rated builds and their mean stability."
        ),
        epilog=LIST_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    listing.set_defaults(handler=command_list)

    show = subparsers.add_parser(
        "show",
        help="print every field of one build",
        description="Print every stored field of one build as label/value pairs.",
        epilog=SHOW_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    show.add_argument("build_id", metavar="<id>", help="id of the build to inspect")
    show.set_defaults(handler=command_show)

    rate = subparsers.add_parser(
        "rate",
        help="set or change a build's 1-5 stability rating",
        description=(
            "Set or change the stability rating of a build. Re-rating an already "
            "rated build reports the change as old -> new."
        ),
        epilog=RATE_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    rate.add_argument("build_id", metavar="<id>", help="id of the build to rate")
    rate.add_argument("score", metavar="<score>", help="stability rating, a whole number from 1 to 5")
    rate.set_defaults(handler=command_rate)

    delete = subparsers.add_parser(
        "delete",
        help="remove a build after a yes/no confirmation",
        description=(
            "Remove a build from the log after a yes/no confirmation. Pass --yes "
            "to delete without the prompt, e.g. from a script."
        ),
        epilog=DELETE_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    delete.add_argument("build_id", metavar="<id>", help="id of the build to delete")
    delete.add_argument("--yes", "-y", action="store_true", help="delete without the confirmation prompt")
    delete.set_defaults(handler=command_delete)

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    handler: Optional[Callable[[argparse.Namespace], int]] = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return EXIT_OK

    try:
        return int(handler(args))
    except DataFileError as exc:
        print(f"error: {exc.path} {exc.detail}", file=sys.stderr)
        print("hint: move the file aside to start a fresh log, for example:", file=sys.stderr)
        print(f"        mv '{exc.path}' '{exc.path}.bak'", file=sys.stderr)
        return EXIT_USER_ERROR
    except UserError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USER_ERROR
    except KeyboardInterrupt:
        print("cancelled", file=sys.stderr)
        return EXIT_USER_ERROR
    except BrokenPipeError:
        # The reader (e.g. `head`) went away; that is not a failure of the tool.
        try:
            sys.stdout.close()
        except OSError:
            pass
        return EXIT_OK
    except OSError as exc:
        print(f"error: {exc.strerror or exc}", file=sys.stderr)
        return EXIT_USER_ERROR


if __name__ == "__main__":
    sys.exit(main())
