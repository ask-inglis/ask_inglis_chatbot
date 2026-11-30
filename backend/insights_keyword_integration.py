"""Combine privacy-processed keyword analytics with learning activity.

Internal processing only. Not authorized for production publication.
"""

from insights_keyword_report import prepare_keyword_report
from insights_keyword_privacy import prepare_private_keyword_topics


def prepare_combined_insights(weeks=4):
    if type(weeks) is not int or weeks not in (4, 8):
        raise ValueError("Keyword analytics support 4 or 8 weeks")

    # Retrieve existing keyword activity.
    keyword_report = prepare_keyword_report(days=weeks * 7)

    # Convert exact counts into internal activity bands.
    private_keywords = prepare_private_keyword_topics(
        keyword_report["topics"]
    )

    # Retrieve existing validated learning activity.
    from insights import prepare_internal_validated_insights

    activity_report = prepare_internal_validated_insights(
        weeks=weeks
    )

    return {
        "status": "internal_only",
        "privacy_approved": False,
        "weeks_requested": weeks,
        "reporting_basis": "chatbot_interactions_not_unique_students",
        "keyword_topics": private_keywords["topics"],
        "activity_report": activity_report,
        "keyword_coverage": {
            "source": "stored_chat_questions",
            "period_days": weeks * 7,
            "counts_represent": "topic_mentions_not_students",
            "complete_history_verified": False,
        },
    }
