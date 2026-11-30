"""Extract approved anatomy topics from questions without saving raw text."""

import re

# Fixed vocabulary: only these approved topic labels can appear in analytics.
ANATOMY_TERMS = {
    "biceps brachii": ("biceps brachii",),
    "musculocutaneous nerve": ("musculocutaneous nerve",),
    "brachial plexus": ("brachial plexus",),
    "femur": ("femur",),
    "humerus": ("humerus",),
    "sciatic nerve": ("sciatic nerve",),
    "median nerve": ("median nerve",),
    "ulnar nerve": ("ulnar nerve",),
    "radial nerve": ("radial nerve",),
    "rotator cuff": ("rotator cuff",),
    "deltoid": ("deltoid",),
    "trapezius": ("trapezius",),
    "quadriceps": ("quadriceps",),
    "hamstrings": ("hamstrings",),
    "carpal tunnel": ("carpal tunnel",),
}


def extract_anatomy_keywords(question: str) -> list[str]:
    """Return unique recognized anatomy topics, never the original question."""
    if not isinstance(question, str):
        return []

    text = question.casefold()[:2000]
    found = []

    for topic, aliases in ANATOMY_TERMS.items():
        for alias in aliases:
            pattern = r"(?<!\w)" + re.escape(alias) + r"(?!\w)"
            if re.search(pattern, text):
                found.append(topic)
                break

    return found


def extract_lecture_topics(question: str, lecture_names: list[str]) -> list[str]:
    """Match question text against known lecture titles."""
    if not isinstance(question, str):
        return []

    text = question.casefold()[:2000]
    found = []

    for lecture in lecture_names:
        if not isinstance(lecture, str):
            continue

        name = lecture.strip()
        if not 3 <= len(name) <= 120:
            continue

        normalized = name.replace("_", " ").replace("-", " ")
        normalized = re.sub(r"\.(pdf|docx|pptx?)$", "", normalized, flags=re.I)
        normalized = re.sub(r"\s+", " ", normalized).strip()

        if not normalized:
            continue

        pattern = r"(?<!\w)" + re.escape(normalized.casefold()) + r"(?!\w)"

        if re.search(pattern, text):
            found.append(name)

    return list(dict.fromkeys(found))
