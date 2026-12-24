import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database.db as db
from core.auth import register_user
from database.aktu_question_banks import COURSE_BANKS
from database.aktu_db import (
    get_aktu_course,
    get_aktu_course_progress,
    get_aktu_courses,
    get_aktu_question_coverage,
    get_aktu_unit_mcqs,
    get_aktu_unit_written_questions,
)


class AktuCatalogTests(unittest.TestCase):
    def setUp(self):
        self.seed_environment = patch.dict(
            os.environ,
            {
                "EXAMGENIUS_DEMO_ACCOUNTS": "1",
                "EXAMGENIUS_ADMIN_EMAIL": "admin@examgenius.local",
                "EXAMGENIUS_ADMIN_PASSWORD": "Admin123!",
            },
        )
        self.seed_environment.start()
        self.temp_dir = tempfile.TemporaryDirectory()
        db.DB_PATH = Path(self.temp_dir.name) / "aktu-test.sqlite3"
        db.initialize_database()

    def tearDown(self):
        self.temp_dir.cleanup()
        self.seed_environment.stop()

    def test_catalog_lists_only_semester_one_courses_and_alternatives(self):
        courses = get_aktu_courses()
        codes = {course["course_code"] for course in courses}
        self.assertEqual(len(courses), 19)
        self.assertEqual(
            sum(course["course_type"] == "Theory" for course in courses), 10
        )
        self.assertEqual(
            sum(course["course_type"].startswith("Lab") for course in courses), 7
        )
        self.assertEqual(
            sum(course["course_type"].startswith("Audit") for course in courses), 1
        )
        self.assertIn("AAS101E", codes)
        self.assertIn("AAS102D", codes)
        self.assertIn("AAI101", codes)
        self.assertIn("AME101A", codes)
        self.assertNotIn("ACS201", codes)
        self.assertNotIn("AAS201", codes)

        with db.connection() as conn:
            profile = conn.execute(
                "SELECT academic_session, semester FROM academic_profiles"
            ).fetchone()
            unit_count = conn.execute("SELECT COUNT(*) FROM academic_units").fetchone()[0]
        self.assertEqual(tuple(profile), ("2026-27", 1))
        self.assertEqual(unit_count, 90)
        self.assertEqual(
            sum(course["unit_count"] for course in courses), unit_count
        )

    def test_syllabus_questions_have_four_options_and_correct_unit_links(self):
        courses = get_aktu_courses()
        mcq_count = 0
        written_count = 0
        for course in courses:
            detail = get_aktu_course(course["id"])
            self.assertIsNotNone(detail)
            for unit in detail["units"]:
                mcqs = get_aktu_unit_mcqs(course["id"], unit["id"])
                written = get_aktu_unit_written_questions(unit["id"])
                mcq_count += len(mcqs)
                written_count += len(written)
                self.assertEqual(len(unit["topics"]), len(set(
                    topic["topic_name"] for topic in unit["topics"]
                )))
                for question in mcqs:
                    self.assertEqual(len(question["options"]), 4)
                    self.assertEqual(len(set(question["options"])), 4)
                    self.assertIn(question["correct_option"], "ABCD")
                    self.assertEqual(question["academic_unit_id"], unit["id"])
                    self.assertEqual(question["course_code"], course["course_code"])
                for question in written:
                    self.assertTrue(question["question_text"].strip())
                    self.assertTrue(question["answer_text"].strip())
                    self.assertTrue(question["explanation"].strip())
                    self.assertIn(
                        question["question_type"],
                        ("short", "long", "viva", "practical"),
                    )

        self.assertGreaterEqual(mcq_count, 2700)
        self.assertGreaterEqual(written_count, 2700)

    def test_aas101e_bank_meets_unit_targets_and_has_valid_answers(self):
        course = next(
            item for item in get_aktu_courses() if item["course_code"] == "AAS101E"
        )
        detail = get_aktu_course(course["id"])
        self.assertEqual(len(detail["units"]), 5)

        for unit in detail["units"]:
            mcqs = get_aktu_unit_mcqs(course["id"], unit["id"])
            short_questions = get_aktu_unit_written_questions(unit["id"], "short")
            long_questions = get_aktu_unit_written_questions(unit["id"], "long")
            self.assertGreaterEqual(len(mcqs), 30)
            self.assertGreaterEqual(len(short_questions), 15)
            self.assertGreaterEqual(len(long_questions), 15)

            for collection in (mcqs, short_questions, long_questions):
                normalized_texts = [
                    " ".join(item.get("question_text", item.get("question", "")).split())
                    .casefold()
                    for item in collection
                ]
                self.assertEqual(len(normalized_texts), len(set(normalized_texts)))
                self.assertTrue(
                    set(item["difficulty"] for item in collection)
                    <= {"Easy", "Medium", "Hard"}
                )
            for question in mcqs:
                self.assertEqual(len(question["options"]), 4)
                self.assertEqual(len(set(option.casefold() for option in question["options"])), 4)
                self.assertIn(question["correct_option"], "ABCD")
                self.assertGreaterEqual(len(question["explanation"].strip()), 12)
            for question in short_questions:
                self.assertGreaterEqual(len(question["answer_text"].strip()), 24)
            authored_long_questions = [
                question
                for question in long_questions
                if "ExamGenius authored practice item" in question["source_label"]
            ]
            self.assertEqual(
                {question["marks"] for question in authored_long_questions},
                {5, 7, 10},
            )
            for question in long_questions:
                if question in authored_long_questions:
                    self.assertGreaterEqual(len(question["answer_text"].strip()), 250)

            self.assertTrue(
                get_aktu_unit_mcqs(course["id"], unit["id"], important_only=True)
            )
            self.assertTrue(
                get_aktu_unit_written_questions(unit["id"], important_only=True)
            )

    def test_question_coverage_report_uses_actual_unit_counts_and_targets(self):
        coverage = get_aktu_question_coverage()
        self.assertEqual(len(coverage), 90)
        quantum_unit = next(
            row
            for row in coverage
            if row["course_code"] == "AAS101E" and row["unit_number"] == 1
        )
        self.assertEqual(
            (
                quantum_unit["mcq_count"],
                quantum_unit["short_count"],
                quantum_unit["long_count"],
                quantum_unit["missing_mcqs"],
                quantum_unit["missing_short"],
                quantum_unit["missing_long"],
                quantum_unit["targets_met"],
            ),
            (31, 17, 15, 0, 0, 0, True),
        )
        lab_units = [row for row in coverage if row["course_type"].startswith("Lab")]
        self.assertTrue(lab_units)
        for lab_unit in lab_units:
            self.assertGreaterEqual(lab_unit["mcq_count"], 30)
            self.assertGreaterEqual(lab_unit["short_count"], 15)
            self.assertGreaterEqual(lab_unit["long_count"], 15)
            self.assertTrue(lab_unit["targets_met"])

    def test_every_authored_course_batch_meets_per_unit_quality_targets(self):
        courses_by_code = {
            course["course_code"]: course for course in get_aktu_courses()
        }
        for course_code, unit_banks in COURSE_BANKS.items():
            course = courses_by_code[course_code]
            detail = get_aktu_course(course["id"])
            self.assertEqual(
                {unit["unit_number"] for unit in detail["units"]},
                set(unit_banks),
                course_code,
            )
            for unit in detail["units"]:
                mcqs = get_aktu_unit_mcqs(course["id"], unit["id"])
                short = get_aktu_unit_written_questions(unit["id"], "short")
                long = get_aktu_unit_written_questions(unit["id"], "long")
                self.assertGreaterEqual(len(mcqs), 30, f"{course_code} unit {unit['unit_number']}")
                self.assertGreaterEqual(len(short), 15, f"{course_code} unit {unit['unit_number']}")
                self.assertGreaterEqual(len(long), 15, f"{course_code} unit {unit['unit_number']}")

                for collection in (mcqs, short, long):
                    texts = [
                        " ".join(
                            item.get("question_text", item.get("question", "")).split()
                        ).casefold()
                        for item in collection
                    ]
                    self.assertEqual(len(texts), len(set(texts)), course_code)
                    self.assertTrue(
                        set(item["difficulty"] for item in collection)
                        <= {"Easy", "Medium", "Hard"}
                    )
                for question in mcqs:
                    self.assertEqual(len(question["options"]), 4)
                    self.assertEqual(
                        len({option.casefold() for option in question["options"]}), 4
                    )
                    self.assertIn(question["correct_option"], "ABCD")
                    self.assertGreaterEqual(len(question["explanation"].strip()), 12)
                for question in long:
                    if "ExamGenius authored practice item" in question["source_label"]:
                        self.assertGreaterEqual(len(question["answer_text"].strip()), 150)

    def test_catalog_initialization_is_idempotent_and_preserves_existing_questions(self):
        with db.connection() as conn:
            topic_id = conn.execute(
                """SELECT topics.id FROM topics
                   JOIN subjects ON subjects.id=topics.subject_id
                   WHERE subjects.name='Computer Science' AND topics.name='Python Basics'"""
            ).fetchone()["id"]
            cursor = conn.execute(
                """INSERT INTO questions
                   (topic_id, question_text, options_json, correct_option, explanation, difficulty)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    topic_id,
                    "Preserved legacy test question?",
                    '["one","two","three","four"]',
                    "A",
                    "Legacy record remains unchanged.",
                    "Easy",
                ),
            )
            legacy_question_id = cursor.lastrowid
            before_count = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]

        db.initialize_database()
        db.initialize_database()
        with db.connection() as conn:
            after_count = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
            legacy_question = conn.execute(
                "SELECT question_text, academic_unit_id FROM questions WHERE id=?",
                (legacy_question_id,),
            ).fetchone()
            course_count = conn.execute(
                "SELECT COUNT(*) FROM academic_courses"
            ).fetchone()[0]
        self.assertEqual(after_count, before_count)
        self.assertEqual(course_count, 19)
        self.assertEqual(
            tuple(legacy_question),
            ("Preserved legacy test question?", None),
        )

    def test_written_bank_and_progress_are_student_scoped(self):
        success, _ = register_user("AKTU Student", "aktu@example.com", "password123")
        self.assertTrue(success)
        with db.connection() as conn:
            user_id = conn.execute(
                "SELECT id FROM users WHERE email='aktu@example.com'"
            ).fetchone()["id"]
            other_user_id = conn.execute(
                "SELECT id FROM users WHERE email='admin@examgenius.local'"
            ).fetchone()["id"]

        course = next(
            item for item in get_aktu_courses() if item["course_code"] == "ACS101"
        )
        detail = get_aktu_course(course["id"])
        unit = detail["units"][0]
        self.assertEqual(
            {item["question_type"] for item in get_aktu_unit_written_questions(unit["id"])},
            {"short", "long"},
        )

        question = get_aktu_unit_mcqs(course["id"], unit["id"], "Easy")[0]
        exam_id = db.create_exam(user_id, "AKTU unit progress", 60, 0, 1)
        db.submit_exam(
            user_id,
            exam_id,
            [question],
            {str(question["id"]): question["correct_option"]},
        )
        own_progress = get_aktu_course_progress(user_id, course["id"])
        other_progress = get_aktu_course_progress(other_user_id, course["id"])
        self.assertEqual(own_progress["responses"], 1)
        self.assertEqual(own_progress["accuracy"], 100)
        self.assertEqual(other_progress["responses"], 0)
        self.assertIsNone(other_progress["accuracy"])

    def test_general_proficiency_does_not_invent_unit_content(self):
        course = next(
            item for item in get_aktu_courses() if item["course_code"] == "AGP151"
        )
        detail = get_aktu_course(course["id"])
        self.assertEqual(detail["units"], [])
        self.assertIn("no unit or topic breakdown", detail["syllabus_note"])


if __name__ == "__main__":
    unittest.main()
