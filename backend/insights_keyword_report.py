"""Internal anatomy keyword analytics from existing chat logs.

Not approved for publication through Professor Insights.
"""

from insights_keyword_counts import count_anatomy_keywords


def prepare_keyword_report(days=28):
    """Return internal keyword counts for a requested period."""
    if type(days) is not int or days not in (28, 56):
        raise ValueError(
            "Keyword reporting currently supports 4 or 8 weeks"
        )

    from chatlog import read_log

    # Chat logs are retained for 90 days by default.
    records = read_log(days=days, limit=20000)

    if len(records) >= 20000:
        raise ValueError(
            "Keyword report may be incomplete: record limit reached"
        )

    return {
        "status": "internal_only",
        "privacy_approved": False,
        "reporting_basis": "keyword_mentions_not_students",
        "days_requested": days,
        "topics": count_anatomy_keywords(records),
    }
