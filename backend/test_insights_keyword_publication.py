import json
import unittest
from datetime import date

import insights_keyword_publication as kp

TODAY = date(2026, 11, 30)  # a Monday
NOTES = {"median", "nerve", "anterior", "interosseous", "femur", "thigh", "supplies", "muscles"}
known = NOTES.__contains__


def run(records, weeks=4):
    return kp.build_keyword_insights(weeks, records=records, today=TODAY, known_word=known)


def rec(day, question, answer="", lectures=None):
    return {
        "ts": f"{day}T10:00:00+00:00",
        "session": "abc123",
        "mode": "ask",
        "question": question,
        "answer": answer,
        "lectures": lectures or [],
        "ms": 100,
    }


class KeywordInsightsTests(unittest.TestCase):
    def setUp(self):
        self.old_min = kp.MIN_COUNT
        kp.MIN_COUNT = 2

    def tearDown(self):
        kp.MIN_COUNT = self.old_min

    def test_counts_fixed_terms_and_bold_terms_found_in_question(self):
        records = [
            rec("2026-11-24", "What does the median nerve supply?", "The **median nerve** supplies the thenar muscles."),
            rec("2026-11-25", "median nerve branches?", "Branches: **anterior interosseous nerve**."),
            rec("2026-11-26", "Tell me about the anterior interosseous nerve", "The **anterior interosseous nerve** supplies deep flexors."),
            rec("2026-11-27", "anterior interosseous nerve function", "**Anterior interosseous nerve** is a branch."),
        ]
        out = run(records)
        terms = {k["term"]: k["mentions"] for k in out["keywords"]}
        self.assertEqual(terms["median nerve"], 2)
        self.assertEqual(terms["anterior interosseous nerve"], 2)

    def test_bold_term_not_in_question_is_not_reported(self):
        records = [rec("2026-11-24", "what is this", "The **secret thing** is here.")] * 3
        out = run(records)
        self.assertEqual(out["keywords"], [])

    def test_student_typed_names_and_masked_values_never_appear(self):
        records = [
            rec("2026-11-24", "I am Priya Sharma, email [email], phone [number]. Where is the femur?",
                "The **femur** is the thigh bone."),
            rec("2026-11-25", "Priya Sharma again: femur length?", "The **femur** is long."),
            rec("2026-11-26", "Priya Sharma: [email] femur", "**Priya Sharma** asked about the **femur**."),
        ]
        out = run(records)
        blob = json.dumps(out).lower()
        for banned in ("priya", "sharma", "[email]", "[number]", "where is the femur", "abc123"):
            self.assertNotIn(banned, blob)
        self.assertEqual([k["term"] for k in out["keywords"]], ["femur"])
        kp.MIN_COUNT = 1  # even with no threshold, the name is not in the notes, so it is rejected
        out = run(records)
        self.assertEqual([k["term"] for k in out["keywords"]], ["femur"])

    def test_nothing_from_answers_when_notes_word_list_is_empty(self):
        records = [rec("2026-11-24", "median nerve", "The **median nerve** supplies muscles.")] * 3
        out = kp.build_keyword_insights(4, records=records, today=TODAY, known_word=lambda w: False)
        self.assertEqual([k["term"] for k in out["keywords"]], ["median nerve"])  # fixed approved list only
        records = [rec("2026-11-24", "interosseous membrane", "The **interosseous membrane**.")] * 3  # not in the fixed list
        out = kp.build_keyword_insights(4, records=records, today=TODAY, known_word=lambda w: False)
        self.assertEqual(out["keywords"], [])

    def test_unsafe_bold_terms_are_rejected(self):
        for bad in ("a@b.com", "call 5551234567", "x", "one two three four five", "<script>"):
            records = [rec("2026-11-24", f"about {bad}", f"The **{bad}** is here.")] * 3
            out = run(records)
            self.assertEqual(out["keywords"], [], bad)

    def test_threshold_hides_rare_terms(self):
        records = [rec("2026-11-24", "deltoid", ""), rec("2026-11-24", "trapezius", ""), rec("2026-11-25", "deltoid", "")]
        out = run(records)
        self.assertEqual([k["term"] for k in out["keywords"]], ["deltoid"])

    def test_lectures_cleaned_and_thresholded(self):
        records = [
            rec("2026-11-24", "q", "", ["Upper_Limb-Lecture.pdf", "bad@x.com"]),
            rec("2026-11-25", "q", "", ["Upper_Limb-Lecture.pdf"]),
            rec("2026-11-25", "q", "", ["Rare.docx"]),
        ]
        out = run(records)
        self.assertEqual(out["lectures"], [{"lecture": "Upper Limb Lecture", "answers": 2}])

    def test_weekly_buckets_cover_every_week_and_ignore_outside_window(self):
        records = [
            rec("2026-11-30", "q"),  # this Monday
            rec("2026-11-24", "q"),
            rec("2026-11-10", "q"),
            rec("2026-10-01", "q"),  # before the window
            {"ts": "not a date", "question": "q"},
            "garbage",
        ]
        out = run(records)
        self.assertEqual(out["period_start"], "2026-11-09")
        self.assertEqual([w["week_start"] for w in out["weekly"]],
                         ["2026-11-09", "2026-11-16", "2026-11-23", "2026-11-30"])
        self.assertEqual([w["questions"] for w in out["weekly"]], [1, 0, 1, 1])
        self.assertEqual(out["total_questions"], 3)

    def test_weeks_validated(self):
        for bad in (0, 1, 5, 26, "4", True, None):
            with self.assertRaises(ValueError):
                kp.build_keyword_insights(bad, records=[], today=TODAY, known_word=known)
        for ok in (4, 8, 12):
            self.assertEqual(run([], ok)["weeks"], ok)

    def test_response_has_only_allowed_fields(self):
        out = run([rec("2026-11-24", "deltoid")] * 3)
        self.assertEqual(
            set(out),
            {"status", "weeks", "period_start", "period_end", "reporting_basis", "total_questions",
             "min_count", "incomplete", "keywords", "lectures", "quiz", "dissection", "gaps",
             "weekly", "privacy"},
        )
        self.assertIs(out["privacy"]["individual_data_exposed"], False)
        self.assertIs(out["privacy"]["raw_text_returned"], False)

    def test_quiz_dissection_and_gaps(self):
        records = [
            rec("2026-11-10", "quiz me on the femur"),
            rec("2026-11-17", "give me a practice question on the femur"),
            rec("2026-11-24", "femur origin"),
            rec("2026-11-12", "deltoid", ""),
            {**rec("2026-11-13", "deltoid layers"), "mode": "dissect"},
            {**rec("2026-11-14", "deltoid"), "mode": "dissect"},
        ]
        out = run(records)
        self.assertEqual(out["quiz"], {"requests": 2, "topics": [{"term": "femur", "mentions": 2}]})
        self.assertEqual(out["dissection"], {"requests": 2, "topics": [{"term": "deltoid", "mentions": 2}]})
        self.assertEqual(out["gaps"], [{"term": "femur", "weeks": 3, "mentions": 3}])

    def test_quiz_text_never_leaks(self):
        out = run([rec("2026-11-10", "quiz me about Priya Sharma's femur")] * 3)
        blob = json.dumps(out).lower()
        self.assertNotIn("priya", blob)
        self.assertNotIn("quiz me", blob)

    def test_start_date_ignores_older_records(self):
        import os
        records = [rec("2026-11-10", "deltoid"), rec("2026-11-12", "deltoid"), rec("2026-11-25", "deltoid"),
                   rec("2026-11-26", "deltoid")]
        os.environ["INSIGHTS_START_DATE"] = "2026-11-20"
        try:
            out = run(records)
            self.assertEqual(out["total_questions"], 2)
            self.assertEqual(out["period_start"], "2026-11-20")
            self.assertEqual([w["week_start"] for w in out["weekly"]][0], "2026-11-09")
            self.assertEqual([w["questions"] for w in out["weekly"]], [0, 0, 2, 0])
            os.environ["INSIGHTS_START_DATE"] = "20/11/2026"
            with self.assertRaises(ValueError):
                run(records)
            os.environ["INSIGHTS_START_DATE"] = "2020-01-01"  # before the window: no effect
            self.assertEqual(run(records)["total_questions"], 4)
        finally:
            os.environ.pop("INSIGHTS_START_DATE", None)


if __name__ == "__main__":
    unittest.main()