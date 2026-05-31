from __future__ import annotations

import json
from functools import cache
from importlib.resources import files
from typing import Any


@cache
def load_fixture(name: str) -> list[dict[str, Any]]:
    fixture_path = files("pulse.fixtures").joinpath(name)
    with fixture_path.open("r", encoding="utf-8") as fixture_file:
        data = json.load(fixture_file)
    if not isinstance(data, list):
        raise ValueError(f"{name} must contain a JSON list")
    return data


def all_fixture_data() -> dict[str, list[dict[str, Any]]]:
    return {
        "companies": load_fixture("companies.json"),
        "snapshots": load_fixture("company_snapshots.json"),
        "jobs": load_fixture("jobs.json"),
        "people": load_fixture("people.json"),
        "web_mentions": load_fixture("web_mentions.json"),
    }
