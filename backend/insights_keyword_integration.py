"""Combine internal keyword analytics with existing activity reporting.

Internal processing only. Not approved for public release.
"""

from insights_keyword_report import prepare_keyword_report


def prepare_combined_insights(weeks=4):
    if type(weeks) is not int or weeks not in (4, 8):
        raise ValueError("Keyword analytics support 4 or 8 weeks")

    keyword_report = prepare_keyword_report(days=weeks * 7)

    # Preserve the existing validated interaction analytics.
    from insights import prepare_internal_validated_insights

    activity_report = prepare_internal_validated_insights(weeks=weeks)

    return {
        "status": "internal_only",
        "privacy_approved": False,
        "weeks_requested": weeks,
        "reporting_basis": "chatbot_interactions_not_unique_students",
        "keyword_topics": keyword_report["topics"],
        "activity_report": activity_report,
    }
