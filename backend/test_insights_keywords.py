"""Checks for the approved anatomy term list used by Insights."""
import time
import unittest
from datetime import date

import insights_keyword_publication as kp
import insights_keywords as ik


def _rec(day, question, mode="ask", answer=""):
    return {"ts": f"{day}T10:00:00", "mode": mode, "question": question, "answer": answer, "lectures": []}


class TermListTests(unittest.TestCase):
    def test_every_alias_is_listed_once(self):
        seen = {}
        for line in ik._TERM_LINES.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            label, _, rest = line.partition(":")
            names = [label.strip().casefold()] + [a.strip().casefold() for a in rest.split("|") if a.strip()]
            for name in names:
                key = " ".join(ik._words(name))
                self.assertNotIn(key, seen, f"'{name}' is used by '{seen.get(key)}' and '{label.strip()}'")
                seen[key] = label.strip()
        self.assertEqual(len(seen), len(ik._ALIAS_TO_TOPIC))

    def test_original_terms_still_work(self):
        for term in ("biceps brachii", "musculocutaneous nerve", "brachial plexus", "femur", "humerus", "sciatic nerve",
                     "median nerve", "ulnar nerve", "radial nerve", "rotator cuff", "deltoid", "trapezius",
                     "quadriceps", "hamstrings", "carpal tunnel"):
            self.assertEqual(ik.extract_anatomy_keywords(f"Where is the {term}?"), [term])

    def test_abdomen_and_spellings(self):
        self.assertEqual(ik.extract_anatomy_keywords("Layers of the abdomen"), ["abdomen"])
        self.assertEqual(ik.extract_anatomy_keywords("abdominal wall muscles"), ["abdomen"])
        self.assertEqual(ik.extract_anatomy_keywords("Tell me about the Abdomen."), ["abdomen"])

    def test_whole_words_only(self):
        self.assertEqual(ik.extract_anatomy_keywords("Subfemurish and abdomens"), [])

    def test_names_and_other_text_never_match(self):
        self.assertEqual(ik.extract_anatomy_keywords("I am Priya Sharma, call me on [number]"), [])

    def test_dissection_card_counts_abdomen(self):
        records = [_rec("2026-12-02", "Dissection guide for the abdomen", mode="dissect") for _ in range(5)]
        out = kp.build_keyword_insights(weeks=4, records=records, today=date(2026, 12, 8), known_word=lambda w: False)
        self.assertEqual(out["dissection"]["topics"], [{"term": "abdomen", "mentions": 5}])
        self.assertEqual(out["keywords"], [{"term": "abdomen", "mentions": 5}])

    def test_fast_on_a_full_log(self):
        questions = ["How do I dissect the abdomen and find the superior mesenteric artery near the pancreas? " * 3,
                     "quiz me on the brachial plexus and the median nerve",
                     "what does the liver do and where is the right kidney relative to the spleen"]
        records = [_rec("2026-12-02", questions[i % 3]) for i in range(20000)]
        start = time.time()
        out = kp.build_keyword_insights(weeks=4, records=records, today=date(2026, 12, 8), known_word=lambda w: False)
        seconds = time.time() - start
        self.assertLess(seconds, 5, f"took {seconds:.1f}s")
        self.assertTrue(out["keywords"])


if __name__ == "__main__":
    unittest.main()