"""Keyword insights for the professor portal, built from the masked chat log.

What may leave this module: counts, anatomy terms, and lecture names. Never a question, an answer, a
conversation id or a time of day.

A term is reported only when it passes one of two tests:
  1. It is in the fixed list of approved anatomy terms (insights_keywords.ANATOMY_TERMS), or
  2. The answer printed it in bold, the student's question also contains it, and every word of four or
     more letters in it appears in the lecture notes themselves (the word list the spell checker keeps).
     A name or any other personal detail typed by a student is not in the notes, so it is rejected.
If the notes word list is empty (for example while the chatbot is still starting), test 2 accepts nothing.

Terms below INSIGHTS_KEYWORD_MIN_COUNT mentions are left out. Counts are mentions, not students: the
chatbot has no login, so the number of different students cannot be known.
"""
import os
import re
import threading
import time
from collections import Counter
from datetime import date, datetime, timedelta

from insights_keywords import extract_anatomy_keywords

ALLOWED_WEEKS = (4, 8, 12)  # 12 weeks = 84 days, inside the 90-day log retention
MIN_COUNT = max(1, int(os.environ.get("INSIGHTS_KEYWORD_MIN_COUNT", "5")))
MAX_TERMS = 15
MAX_LECTURES = 10
RECORD_LIMIT = 20000
CACHE_SECONDS = 600

_BOLD = re.compile(r"\*\*([^*\n]{3,40})\*\*")
_SAFE_TERM = re.compile(r"[a-z][a-z '\-]{1,38}[a-z]")
_STOP = {"note", "notes", "answer", "source", "sources", "summary", "key points", "tip", "study tip", "yes", "no"}

_QUIZ = re.compile(r"\b(quiz|practice (?:question|mcq)s?|mcqs?|test me)\b", re.I)
MIN_GAP_WEEKS = 3  # a term is a "repeat" topic when asked in at least this many different weeks

_cache: dict = {}
_lock = threading.Lock()


def _clean_lecture(name) -> str | None:
    """Readable lecture name from a file name, or None when it does not look like one."""
    if not isinstance(name, str):
        return None
    text = re.sub(r"\.(pdf|docx|pptx?|txt)$", "", name.strip(), flags=re.I)
    text = re.sub(r"[_\-]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if not 3 <= len(text) <= 100 or re.search(r"[@<>\[\]\x00-\x1f]", text):
        return None
    return text


def _notes_know(word: str) -> bool:
    """True when the lecture notes use this word at least twice (same list the spell checker uses)."""
    try:
        from typos import _counts, _lock
    except ImportError:
        return False
    with _lock:
        return _counts.get(word, 0) >= 2


def _terms_for_record(record: dict, known_word) -> set[str]:
    question = record.get("question")
    if not isinstance(question, str):
        return set()
    found = set(extract_anatomy_keywords(question))
    answer = record.get("answer")
    if isinstance(answer, str):
        text = question.casefold()[:2000]
        for raw in _BOLD.findall(answer[:8000]):
            term = " ".join(raw.split()).strip(" -'").casefold()
            if term in _STOP or len(term.split()) > 4 or not _SAFE_TERM.fullmatch(term):
                continue
            long_words = [w for w in re.findall(r"[a-z]+", term) if len(w) >= 4]
            if not long_words or not all(known_word(w) for w in long_words):
                continue
            if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text):
                found.add(term)
    return found


def _parse_day(ts) -> date | None:
    try:
        return datetime.fromisoformat(str(ts)).date()
    except ValueError:
        return None


def _start_date() -> date | None:
    """INSIGHTS_START_DATE (YYYY-MM-DD): questions logged before this day are ignored (old test data)."""
    raw = os.environ.get("INSIGHTS_START_DATE", "").strip()
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError("INSIGHTS_START_DATE must look like 2026-12-01") from exc


def _window(weeks: int, today: date) -> tuple[date, int]:
    """Monday of the first week, and how many days back the log must be read."""
    this_monday = today - timedelta(days=today.weekday())
    start = this_monday - timedelta(weeks=weeks - 1)
    return start, (today - start).days + 1


def _build(records: list[dict], weeks: int, today: date, known_word) -> dict:
    start, _ = _window(weeks, today)  # a Monday: week buckets are built from it
    first_day = _start_date()
    cutoff = max(start, first_day) if first_day else start
    terms: Counter = Counter()
    lectures: Counter = Counter()
    per_week: Counter = Counter()
    quiz_terms: Counter = Counter()
    guide_terms: Counter = Counter()
    weeks_seen: dict = {}
    quiz_total = guide_total = total = 0

    for record in records:
        if not isinstance(record, dict):
            continue
        day = _parse_day(record.get("ts"))
        if day is None or day < cutoff or day > today:
            continue
        total += 1
        monday = day - timedelta(days=day.weekday())
        per_week[monday] += 1
        here = _terms_for_record(record, known_word)
        terms.update(here)
        for term in here:
            weeks_seen.setdefault(term, set()).add(monday)
        question = record.get("question")
        if isinstance(question, str) and _QUIZ.search(question):
            quiz_total += 1
            quiz_terms.update(here)
        if record.get("mode") == "dissect":
            guide_total += 1
            guide_terms.update(here)
        names = record.get("lectures")
        if isinstance(names, list):
            cleaned = {_clean_lecture(n) for n in names}
            lectures.update(n for n in cleaned if n)

    shown_terms = sorted(
        ((t, c) for t, c in terms.items() if c >= MIN_COUNT), key=lambda item: (-item[1], item[0])
    )
    shown_lectures = sorted(
        ((n, c) for n, c in lectures.items() if c >= MIN_COUNT), key=lambda item: (-item[1], item[0])
    )

    def ranked(counter):
        rows = sorted(((t, c) for t, c in counter.items() if c >= MIN_COUNT), key=lambda i: (-i[1], i[0]))
        return [{"term": t, "mentions": c} for t, c in rows[:MAX_TERMS]]

    repeat = Counter({t: len(w) for t, w in weeks_seen.items() if len(w) >= MIN_GAP_WEEKS and terms[t] >= MIN_COUNT})
    gaps = sorted(repeat.items(), key=lambda i: (-i[1], -terms[i[0]], i[0]))[:MAX_TERMS]

    return {
        "status": "keyword_insights",
        "weeks": weeks,
        "period_start": min(cutoff, today).isoformat(),
        "period_end": today.isoformat(),
        "reporting_basis": "mentions_in_masked_chat_logs_not_students",
        "total_questions": total,
        "min_count": MIN_COUNT,
        "incomplete": len(records) >= RECORD_LIMIT,
        "keywords": [{"term": t, "mentions": c} for t, c in shown_terms[:MAX_TERMS]],
        "lectures": [{"lecture": n, "answers": c} for n, c in shown_lectures[:MAX_LECTURES]],
        "quiz": {"requests": quiz_total, "topics": ranked(quiz_terms)},
        "dissection": {"requests": guide_total, "topics": ranked(guide_terms)},
        "gaps": [{"term": t, "weeks": w, "mentions": terms[t]} for t, w in gaps],
        "weekly": [
            {
                "week_start": (start + timedelta(weeks=i)).isoformat(),
                "questions": per_week.get(start + timedelta(weeks=i), 0),
            }
            for i in range(weeks)
        ],
        "privacy": {
            "individual_data_exposed": False,
            "raw_text_returned": False,
            "message": (
                "Counts of anatomy terms and lectures in masked chat logs. "
                "No questions, answers or conversations are shown, and counts are not students."
            ),
        },
    }


def build_keyword_insights(
    weeks: int = 4, records: list[dict] | None = None, today: date | None = None, known_word=None
) -> dict:
    """Return the keyword report. `records`, `today` and `known_word` exist for tests; normally the chat log is read."""
    if type(weeks) is not int or weeks not in ALLOWED_WEEKS:
        raise ValueError("weeks must be 4, 8 or 12")
    today = today or datetime.utcnow().date()
    known_word = known_word or _notes_know

    if records is not None:
        return _build(records, weeks, today, known_word)

    with _lock:
        hit = _cache.get((weeks, today))
        if hit and time.time() - hit[0] < CACHE_SECONDS:
            return hit[1]

    from chatlog import read_log  # imported here so this file loads without the whole backend

    _, days = _window(weeks, today)
    result = _build(read_log(days=days, limit=RECORD_LIMIT), weeks, today, known_word)
    with _lock:
        _cache.clear()
        _cache[(weeks, today)] = (time.time(), result)
    return result