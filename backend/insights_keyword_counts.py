"""Count recognized anatomy topics without retaining raw conversations."""

from collections import Counter

from insights_keywords import (
    extract_anatomy_keywords,
    extract_lecture_topics,
)


def count_anatomy_keywords(records):
    """Count anatomy keyword mentions across chat records."""
    counts = Counter()

    for record in records:
        if not isinstance(record, dict):
            continue

        question = record.get("question", "")
        lectures = record.get("lectures", [])

        if not isinstance(question, str):
            continue

        if not isinstance(lectures, list):
            lectures = []

        # Recognize fixed anatomy keywords.
        topics = set(extract_anatomy_keywords(question))

        # Match question text against lecture names already used.
        topics.update(extract_lecture_topics(question, lectures))

        # Count each recognized topic once per question.
        counts.update(topics)

    return dict(
        sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    )
