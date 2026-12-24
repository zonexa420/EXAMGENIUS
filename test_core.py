import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database.db as db
from core.auth import authenticate, register_user
from core.analytics import get_performance_insights
from core.quiz import (
    _count_answered_questions,
    _normalize_answer,
    _set_exam_navigation,
    _sync_exam_navigation,
)
from core.security import hash_password, verify_password


class SecurityTests(unittest.TestCase):
    def test_password_hash_is_salted_and_verifiable(self):
        first = hash_password("correct horse battery")
        second = hash_password("correct horse battery")
        self.assertNotEqual(first, second)
        self.assertTrue(verify_password("correct horse battery", first))
        self.assertFalse(verify_password("wrong password", first))


class QuizAnswerTests(unittest.TestCase):
    def test_answer_labels_convert_to_options(self):
        self.assertEqual(_normalize_answer("C. Newton"), "C")
        self.assertIsNone(_normalize_answer("— Select an answer —"))
        self.assertIsNone(_normalize_answer(None))

    def test_exam_answer_count_includes_saved_and_visible_responses(self):
        questions = [{"id": 1}, {"id": 2}, {"id": 3}]
        saved_answers = {"1": "B"}
        visible_answers = {
            "1": None,
            "2": "A. option",
            "3": "— Select an answer —",
        }
        self.assertEqual(
            _count_answered_questions(questions, saved_answers, visible_answers),
            2,
        )

    def test_exam_navigation_saves_the_visible_answer_before_switching(self):
        state = {
            "active_exam": {"id": 7, "questions": [{"id": 11}, {"id": 22}]},
            "exam_nav_7": 0,
            "exam_jump_7": 0,
            "answer_7_11": "B. option",
        }
        with patch("core.quiz.st.session_state", state):
            _set_exam_navigation(7, 1)

        self.assertEqual(state["exam_answers_7"], {"11": "B"})
        self.assertEqual(state["exam_nav_7"], 1)
        self.assertEqual(state["exam_jump_7"], 1)

    def test_exam_navigation_recovers_when_jump_widget_state_is_missing(self):
        state = {"exam_nav_7": 1}
        with patch("core.quiz.st.session_state", state):
            _sync_exam_navigation(7)

        self.assertEqual(state["exam_nav_7"], 1)
        self.assertEqual(state["exam_jump_7"], 1)


class DatabaseFlowTests(unittest.TestCase):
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
        db.DB_PATH = Path(self.temp_dir.name) / "test.db"
        db.initialize_database()

    def tearDown(self):
        self.temp_dir.cleanup()
        self.seed_environment.stop()

    def test_fresh_database_only_seeds_configured_administrator(self):
        db.DB_PATH = Path(self.temp_dir.name) / "configured-admin.db"
        with patch.dict(
            os.environ,
            {
                "EXAMGENIUS_DEMO_ACCOUNTS": "",
                "EXAMGENIUS_ADMIN_EMAIL": "owner@example.test",
                "EXAMGENIUS_ADMIN_PASSWORD": "unique-deployment-password",
            },
        ):
            db.initialize_database()

        with db.connection() as conn:
            users = conn.execute(
                "SELECT email, role FROM users ORDER BY email"
            ).fetchall()
        self.assertEqual([(row["email"], row["role"]) for row in users], [
            ("owner@example.test", "admin")
        ])

    def test_registration_login_and_exam_submission(self):
        success, _ = register_user("Test Student", "test@example.com", "password123")
        self.assertTrue(success)
        self.assertEqual(authenticate("test@example.com", "password123")["role"], "student")
        self.assertIsNone(authenticate("test@example.com", "incorrect"))
        duplicate, _ = register_user("Second Name", "TEST@example.com", "password123")
        self.assertFalse(duplicate)

        with db.connection() as conn:
            user_id = conn.execute(
                "SELECT id FROM users WHERE email = ?", ("test@example.com",)
            ).fetchone()["id"]
        question = db.get_questions()[0]
        exam_id = db.create_exam(user_id, "Test exam", 60, 0.25, 1)
        result = db.submit_exam(
            user_id,
            exam_id,
            [question],
            {str(question["id"]): question["correct_option"]},
        )
        self.assertEqual(result["score"], 1)
        self.assertEqual(result["percentage"], 100)
        with self.assertRaises(ValueError):
            db.submit_exam(user_id, exam_id, [question], {})

    def test_completed_exam_review_uses_saved_question_snapshot(self):
        success, _ = register_user("Review Student", "review@example.com", "password123")
        self.assertTrue(success)
        with db.connection() as conn:
            user_id = conn.execute(
                "SELECT id FROM users WHERE email = ?", ("review@example.com",)
            ).fetchone()["id"]
            another_user_id = conn.execute(
                "SELECT id FROM users WHERE email = ?", ("admin@examgenius.local",)
            ).fetchone()["id"]

        question = db.get_questions()[0]
        exam_id = db.create_exam(user_id, "History review test", 60, 0, 1)
        db.submit_exam(
            user_id,
            exam_id,
            [question],
            {str(question["id"]): question["correct_option"]},
        )
        review = db.get_exam_review(user_id, exam_id)
        self.assertEqual(review["correct_count"], 1)
        self.assertEqual(review["incorrect_count"], 0)
        self.assertEqual(review["unanswered_count"], 0)
        self.assertEqual(review["answers"][0]["question_text"], question["question_text"])
        self.assertEqual(review["answers"][0]["correct_option"], question["correct_option"])
        self.assertEqual(review["answers"][0]["selected_option"], question["correct_option"])
        self.assertEqual(review["answers"][0]["options"][0]["key"], "A")

        changed_options = ["Edited option A", "Edited option B", "Edited option C", "Edited option D"]
        db.save_question(
            question["topic_id"],
            "This question was edited after the exam.",
            changed_options,
            "D",
            "This explanation was also edited.",
            "Hard",
            question["id"],
        )
        historical_review = db.get_exam_review(user_id, exam_id)
        self.assertEqual(
            historical_review["answers"][0]["question_text"], question["question_text"]
        )
        self.assertEqual(historical_review["answers"][0]["options"], review["answers"][0]["options"])
        self.assertEqual(
            historical_review["answers"][0]["explanation"], question["explanation"]
        )
        with self.assertRaisesRegex(ValueError, "not found for this account"):
            db.get_exam_review(another_user_id, exam_id)

        updated_question = next(
            item for item in db.get_questions() if item["id"] == question["id"]
        )
        wrong_option = next(
            option for option in "ABCD" if option != updated_question["correct_option"]
        )
        wrong_exam_id = db.create_exam(user_id, "Incorrect answer review", 60, 0, 1)
        db.submit_exam(
            user_id,
            wrong_exam_id,
            [updated_question],
            {str(updated_question["id"]): wrong_option},
        )
        wrong_review = db.get_exam_review(user_id, wrong_exam_id)
        self.assertEqual(wrong_review["correct_count"], 0)
        self.assertEqual(wrong_review["incorrect_count"], 1)
        wrong_choices = wrong_review["answers"][0]["options"]
        selected_choice = next(
            option for option in wrong_choices if option["is_selected"]
        )
        correct_choice = next(
            option for option in wrong_choices if option["is_correct"]
        )
        self.assertFalse(selected_choice["is_correct"])
        self.assertFalse(correct_choice["is_selected"])

    def test_subject_filter_and_saved_attempt_analytics(self):
        subjects = db.get_subjects()
        mathematics = next(subject for subject in subjects if subject["name"] == "Mathematics")
        science = next(subject for subject in subjects if subject["name"] == "Science")
        math_questions = db.get_questions(subject_id=mathematics["id"], difficulty="Easy")
        science_questions = db.get_questions(subject_id=science["id"], difficulty="Easy")
        self.assertTrue(math_questions)
        self.assertTrue(science_questions)
        self.assertTrue(all(q["subject_name"] == "Mathematics" for q in math_questions))
        self.assertTrue(all(q["subject_name"] == "Science" for q in science_questions))

        with db.connection() as conn:
            student_id = conn.execute(
                "SELECT id FROM users WHERE email = ?", ("student@examgenius.local",)
            ).fetchone()["id"]
        question = math_questions[0]
        exam_id = db.create_exam(student_id, "Mathematics practice", 60, 0, 1)
        db.submit_exam(
            student_id,
            exam_id,
            [question],
            {str(question["id"]): question["correct_option"]},
        )
        subject_results = db.get_subject_results(student_id)
        math_result = next(row for row in subject_results if row["subject"] == "Mathematics")
        self.assertEqual(math_result["accuracy"], 100)

        attempt = next(row for row in db.get_admin_exam_history() if row["id"] == exam_id)
        self.assertEqual(attempt["student"], "Demo Student")
        self.assertEqual(attempt["answered_count"], 1)
        self.assertEqual(attempt["percentage"], 100)

    def test_dashboard_average_is_not_weighted_by_question_count(self):
        with db.connection() as conn:
            student_id = conn.execute(
                "SELECT id FROM users WHERE email = ?", ("student@examgenius.local",)
            ).fetchone()["id"]
        questions = db.get_questions(difficulty="Easy")[:3]

        one_question_exam = db.create_exam(student_id, "One question", 60, 0, 1)
        db.submit_exam(
            student_id,
            one_question_exam,
            questions[:1],
            {str(questions[0]["id"]): questions[0]["correct_option"]},
        )
        three_question_exam = db.create_exam(student_id, "Three questions", 60, 0, 3)
        db.submit_exam(student_id, three_question_exam, questions, {})

        summary = db.get_user_summary(student_id)
        self.assertEqual(summary["exam_count"], 2)
        self.assertEqual(summary["average_percentage"], 50)
        self.assertEqual(summary["questions_answered"], 1)

    def test_seed_bank_supports_each_difficulty_and_negative_marking(self):
        for difficulty in ("Easy", "Medium", "Hard"):
            self.assertGreaterEqual(len(db.get_questions(difficulty=difficulty)), 5)

        with db.connection() as conn:
            user_id = conn.execute(
                "SELECT id FROM users WHERE email = ?", ("student@examgenius.local",)
            ).fetchone()["id"]
        questions = db.get_questions(difficulty="Easy")[:2]
        exam_id = db.create_exam(user_id, "Negative marking test", 60, 0.25, 2)
        wrong_option = next(
            option for option in "ABCD" if option != questions[0]["correct_option"]
        )
        result = db.submit_exam(
            user_id,
            exam_id,
            questions,
            {str(questions[0]["id"]): wrong_option},
        )
        self.assertEqual(result["score"], -0.25)
        self.assertEqual(result["percentage"], 0)

    def test_admin_question_crud_and_ml_threshold(self):
        with db.connection() as conn:
            user_id = conn.execute(
                "SELECT id FROM users WHERE email = ?", ("student@examgenius.local",)
            ).fetchone()["id"]
        topic = db.get_topics()[0]
        db.save_question(
            topic["id"], "What is 3 + 4?", ["5", "6", "7", "8"],
            "C", "Add the two numbers.", "Easy",
        )
        question = next(q for q in db.get_questions() if q["question_text"] == "What is 3 + 4?")
        db.save_question(
            topic["id"], "What is 4 + 4?", ["6", "7", "8", "9"],
            "C", "Add the two numbers.", "Medium", question["id"],
        )
        updated = next(q for q in db.get_questions() if q["id"] == question["id"])
        self.assertEqual(updated["question_text"], "What is 4 + 4?")
        db.delete_question(question["id"])
        self.assertNotIn(question["id"], [q["id"] for q in db.get_questions(active_only=False)])

        exam_question = db.get_questions()[0]
        for is_correct in (True, False, True):
            exam_id = db.create_exam(user_id, "ML test", 60, 0, 1)
            answer = exam_question["correct_option"]
            if not is_correct:
                answer = next(option for option in "ABCD" if option != answer)
            db.submit_exam(user_id, exam_id, [exam_question], {str(exam_question["id"]): answer})
        insights = get_performance_insights(user_id)
        self.assertIsNotNone(insights["ml_prediction"])
        self.assertGreaterEqual(insights["ml_prediction"], 0)
        self.assertLessEqual(insights["ml_prediction"], 100)


if __name__ == "__main__":
    unittest.main()
