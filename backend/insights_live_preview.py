"""Read-only internal preview preparation; not approved for publication."""

from insights import _read_json, USAGE_PATH
from insights_validated_pipeline import prepare_validated_report
from insights_disclosure_policy import activity_band, prepare_banded_topics


def prepare_live_preview():
    usage = _read_json(USAGE_PATH, {"weeks": {}})

    if not isinstance(usage, dict) or not isinstance(usage.get("weeks"), dict):
        raise ValueError("Invalid GitHub usage data")

    report = prepare_validated_report(usage, weeks=4)

    topics = prepare_banded_topics(report)["topics"]

    quizzes = [
        {
            "lecture": row["lecture"],
            "attempt_level": activity_band(row["answered"]),
        }
        for row in report["quiz_performance"]
        if activity_band(row["answered"]) is not None
    ]

    weekly = [
        {
            "week": row["week"],
            "activity_level": activity_band(row["answers"]) or "suppressed",
        }
        for row in report["weekly_trends"]
    ]

    return {
        "status": "internal_preview_only",
        "reporting_basis": "interactions_not_unique_students",
        "topics": topics,
        "quizzes": quizzes,
        "weekly_trends": weekly,
    }
