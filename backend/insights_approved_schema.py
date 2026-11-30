"""Validate the structure of externally approved Insights reports.

Schema validation does NOT establish contributor verification,
privacy approval, or authorization to publish.
"""

import re
from datetime import date

LEVELS = {"low", "moderate", "high", "very_high"}
PERIODS = {4, 8, 12, 26}
WEEK_PATTERN = re.compile(r"^\d{4}-W\d{2}$")


def validate_approved_report(data):
    if not isinstance(data, dict):
        raise ValueError("Invalid report")

    required = {
        "schema_version",
        "weeks_requested",
        "frequently_asked_topics",
        "quiz_performance",
        "weekly_trends",
    }

    if set(data) != required:
        raise ValueError("Unexpected report fields")

    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise ValueError("Invalid schema version")

    if type(data["weeks_requested"]) is not int or data["weeks_requested"] not in PERIODS:
        raise ValueError("Invalid reporting period")

    sections = {
        "frequently_asked_topics": ("lecture", "activity_level"),
        "quiz_performance": ("lecture", "attempt_level"),
        "weekly_trends": ("week", "activity_level"),
    }

    result = {
        "schema_version": 1,
        "weeks_requested": data["weeks_requested"],
    }

    for section, fields in sections.items():
        rows = data[section]

        if not isinstance(rows, list) or len(rows) > 26:
            raise ValueError("Invalid report section")

        validated = []
        seen = set()

        for row in rows:
            if not isinstance(row, dict) or set(row) != set(fields):
                raise ValueError("Invalid report row")

            identifier, level_field = fields
            name = row[identifier]
            level = row[level_field]

            if not isinstance(name, str) or not 1 <= len(name.strip()) <= 300:
                raise ValueError("Invalid report identifier")

            if level not in LEVELS:
                raise ValueError("Invalid activity level")

            name = name.strip()

            if identifier == "week":
                if not WEEK_PATTERN.fullmatch(name):
                    raise ValueError("Invalid week")
                year, week = map(int, name.split("-W"))
                try:
                    date.fromisocalendar(year, week, 1)
                except ValueError as exc:
                    raise ValueError("Invalid ISO week") from exc

            duplicate_key = name.casefold()

            if duplicate_key in seen:
                raise ValueError("Duplicate report item")

            seen.add(duplicate_key)
            validated.append({
                identifier: name.strip(),
                level_field: level,
            })

        result[section] = validated

    return result
