"""Seed a CairnCast log with a handful of realistic example builds.

Idempotent: if the log already holds any build, nothing is written. Writes
through cairncast's own atomic writer, so the file is never left half-written.

    python3 seed.py                 # seeds ~/.cairncast/builds.json
    CAIRNCAST_HOME=/tmp/demo python3 seed.py
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from typing import Any

import cairncast

EXAMPLES: list[dict[str, Any]] = [
    {
        "name": "Balanced arch",
        "stones": 9,
        "notes": "Nine stones, widest span so far; the capstone rests on two contact points.",
        "wind_speed_kmh": 12,
        "wind_gust_kmh": 18,
        "wind_direction": "NW",
        "rating": 4,
        "days_ago": 28,
    },
    {
        "name": "Harbour wall stack",
        "stones": 6,
        "notes": "Flat slate from the tideline, stacked at slack water before the ferry wake.",
        "wind_speed_kmh": 22,
        "wind_gust_kmh": 31,
        "wind_direction": "SW",
        "rating": 2,
        "days_ago": 21,
    },
    {
        "name": "Chalk spine",
        "stones": 5,
        "notes": "",
        "wind_speed_kmh": 0,
        "wind_gust_kmh": None,
        "wind_direction": "calm",
        "rating": 5,
        "days_ago": 14,
    },
    {
        "name": "The leaning tower of Dunbar",
        "stones": 7,
        "notes": "Seven flint nodules; the base rolled twice before it finally held.",
        "wind_speed_kmh": 8.5,
        "wind_gust_kmh": 15,
        "wind_direction": "E",
        "rating": None,
        "days_ago": 7,
    },
    {
        "name": "One-stone study",
        "stones": 1,
        "notes": "One beach cobble balanced on its narrowest face - a test, not a cairn.",
        "wind_speed_kmh": 31,
        "wind_gust_kmh": 44,
        "wind_direction": "N",
        "rating": 1,
        "days_ago": 1,
    },
]


def main() -> int:
    path = cairncast.log_path()
    document = cairncast.read_log(path)
    if document["builds"]:
        print(f"log already holds {len(document['builds'])} build(s) at {path} - nothing seeded")
        return 0

    now = datetime.now().astimezone().replace(microsecond=0)
    for offset, example in enumerate(EXAMPLES):
        created = now - timedelta(days=int(example["days_ago"]), hours=offset)
        build = {
            "id": document["next_id"],
            "name": example["name"],
            "stones": example["stones"],
            "notes": example["notes"],
            "wind_speed_kmh": example["wind_speed_kmh"],
            "wind_gust_kmh": example["wind_gust_kmh"],
            "wind_direction": example["wind_direction"],
            "rating": example["rating"],
            "created_at": created.isoformat(),
        }
        document["builds"].append(build)
        document["next_id"] = build["id"] + 1

    cairncast.write_log(path, document)
    print(f"seeded {len(EXAMPLES)} example builds into {path}")
    print(f"next build id will be #{document['next_id']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
