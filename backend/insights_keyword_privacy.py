"""Privacy safeguards for internal anatomy keyword analytics.

Interaction counts do not establish distinct student contributors.
This module does not authorize production publication.
"""

from insights_disclosure_policy import activity_band


def prepare_private_keyword_topics(keyword_counts):
    """Convert keyword counts into internal activity categories."""

    if not isinstance(keyword_counts, dict):
        raise ValueError("Invalid keyword counts")

    topics = []

    for topic, count in keyword_counts.items():
        if not isinstance(topic, str) or not topic.strip():
            raise ValueError("Invalid anatomy topic")

        if type(count) is not int or count < 0:
            raise ValueError("Invalid interaction count")

        level = activity_band(count)

        # Suppress groups with fewer than 10 interactions.
        if level is None:
            continue

        topics.append({
            "topic": topic,
            "activity_level": level,
        })

    return {
        "status": "internal_only",
        "privacy_approved": False,
        "reporting_basis": "keyword_mentions_not_unique_students",
        "topics": topics,
    }
