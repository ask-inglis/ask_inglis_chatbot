"""Aggregate anatomy keyword mentions without storing conversations."""

from collections import Counter
from insights_keywords import extract_anatomy_keywords


def count_anatomy_keywords(records):
    """Count recognized anatomy topics across chat records."""
    counts = Counter()

    for record in records:
        if not isinstance(record, dict):
            continue

        question = record.get("question", "")
        topics = extract_anatomy_keywords(question)

        # Each topic is counted at most once per question.
        counts.update(topics)

    return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))
