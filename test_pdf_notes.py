import os
import tempfile
import sqlite3
import unittest
from pathlib import Path
from unittest.mock import patch

from core.pdf_notes import (
    InsufficientSourceContentError,
    PDFExtractionError,
    extract_pdf_text,
    generate_grounded_questions,
)
import database.db as db
from core.auth import register_user


def build_text_pdf(text):
    content = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(content)).encode("ascii") + b" >>\nstream\n"
        + content
        + b"\nendstream",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for object_id, body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{object_id} 0 obj\n".encode("ascii"))
        pdf.extend(body + b"\nendobj\n")
    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf)


def definition_notes(count=10):
    return "\n".join(
        f"Concept {number} is the distinct learning principle number {number} "
        "used to explain a core idea in the course."
        for number in range(1, count + 1)
    )


class PDFExtractionTests(unittest.TestCase):
    def test_extracts_text_and_document_metadata(self):
        pdf = build_text_pdf("The notes contain selectable study text.")
        extracted = extract_pdf_text("study.pdf", pdf)
        self.assertIn("selectable study text", extracted.text)
        self.assertEqual(extracted.page_count, 1)
        self.assertEqual(len(extracted.sha256), 64)

    def test_rejects_bad_type_size_signature_and_scanned_pdf(self):
        with self.assertRaises(PDFExtractionError):
            extract_pdf_text("notes.txt", b"%PDF-1.4")
        with self.assertRaises(PDFExtractionError):
            extract_pdf_text("notes.pdf", b"%PDF-1.4", max_bytes=4)
        with self.assertRaises(PDFExtractionError):
            extract_pdf_text("notes.pdf", b"not a pdf")
        with self.assertRaisesRegex(PDFExtractionError, "OCR is not available"):
            extract_pdf_text("scanned.pdf", build_text_pdf(""))

    def test_rejects_text_beyond_extraction_limit(self):
        with self.assertRaisesRegex(PDFExtractionError, "extractable characters"):
            extract_pdf_text(
                "notes.pdf",
                build_text_pdf("The notes contain selectable study text."),
                max_characters=5,
            )

    def test_rejects_malformed_pdf(self):
        with self.assertRaises(PDFExtractionError):
            extract_pdf_text("broken.pdf", b"%PDF-1.4\nthis is not a PDF")


class GroundedGenerationTests(unittest.TestCase):
    def test_generates_four_option_questions_with_source_explanations(self):
        questions = generate_grounded_questions(definition_notes(), 10, "Medium")
        self.assertEqual(len(questions), 10)
        for question in questions:
            self.assertEqual(len(question["options"]), 4)
            self.assertEqual(len(set(question["options"])), 4)
            self.assertIn(question["correct_option"], "ABCD")
            self.assertIn(question["source_sentence"], question["explanation"])
            self.assertIn(question["question_text"].split("describes ", 1)[1][:-1],
                          question["source_sentence"])

    def test_does_not_repeat_terms_or_make_unsupported_questions(self):
        notes = definition_notes(10) + "\n" + definition_notes(1)
        with self.assertRaises(InsufficientSourceContentError) as context:
            generate_grounded_questions(notes, 20, "Easy")
        self.assertEqual(context.exception.available_count, 10)

    def test_rejects_unavailable_question_count(self):
        with self.assertRaises(ValueError):
            generate_grounded_questions(definition_notes(), 5, "Easy")


class PrivateNoteQuestionTests(unittest.TestCase):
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
        db.DB_PATH = Path(self.temp_dir.name) / "notes-test.db"
        db.initialize_database()

    def tearDown(self):
        self.temp_dir.cleanup()
        self.seed_environment.stop()

    def test_existing_database_schema_is_migrated(self):
        test_database = db.DB_PATH
        legacy_database = Path(self.temp_dir.name) / "legacy.db"
        legacy_connection = sqlite3.connect(legacy_database)
        try:
            conn = legacy_connection
            conn.executescript(
                """
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL,
                    password_hash TEXT NOT NULL, role TEXT NOT NULL, created_at TEXT
                );
                CREATE TABLE subjects (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
                CREATE TABLE topics (
                    id INTEGER PRIMARY KEY, subject_id INTEGER NOT NULL, name TEXT NOT NULL
                );
                CREATE TABLE questions (
                    id INTEGER PRIMARY KEY, topic_id INTEGER NOT NULL,
                    question_text TEXT NOT NULL, options_json TEXT NOT NULL,
                    correct_option TEXT NOT NULL, explanation TEXT NOT NULL,
                    difficulty TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE examinations (
                    id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, title TEXT NOT NULL,
                    started_at TEXT NOT NULL, completed_at TEXT,
                    duration_seconds INTEGER NOT NULL, negative_marking REAL NOT NULL,
                    total_questions INTEGER NOT NULL
                );
                CREATE TABLE student_answers (
                    id INTEGER PRIMARY KEY,
                    examination_id INTEGER NOT NULL,
                    question_id INTEGER NOT NULL,
                    selected_option TEXT,
                    is_correct INTEGER NOT NULL,
                    points REAL NOT NULL,
                    UNIQUE(examination_id, question_id)
                );
                CREATE TABLE results (
                    id INTEGER PRIMARY KEY, examination_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL, score REAL NOT NULL,
                    max_score REAL NOT NULL, percentage REAL NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                INSERT INTO users VALUES
                    (1, 'Legacy Student', 'legacy@example.com', 'old-hash', 'student', CURRENT_TIMESTAMP);
                INSERT INTO subjects VALUES (1, 'Legacy Subject');
                INSERT INTO topics VALUES (1, 1, 'Legacy Topic');
                INSERT INTO questions VALUES (
                    1, 1, 'What is saved history?', '["First", "Second", "Third", "Fourth"]',
                    'B', 'This explanation predates the review feature.', 'Easy', 1, CURRENT_TIMESTAMP
                );
                INSERT INTO examinations VALUES (
                    1, 1, 'Legacy attempt', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 60, 0, 1
                );
                INSERT INTO student_answers VALUES (1, 1, 1, 'B', 1, 1.0);
                INSERT INTO results VALUES (1, 1, 1, 1.0, 1.0, 100.0, CURRENT_TIMESTAMP);
                """
            )
        finally:
            legacy_connection.close()
        try:
            db.DB_PATH = legacy_database
            db.initialize_database()
            with db.connection() as conn:
                columns = {
                    row["name"] for row in conn.execute("PRAGMA table_info(questions)")
                }
                self.assertIn("source_document_id", columns)
                answer_columns = {
                    row["name"] for row in conn.execute(
                        "PRAGMA table_info(student_answers)"
                    )
                }
                self.assertIn("question_text_snapshot", answer_columns)
                self.assertIsNotNone(
                    conn.execute(
                        "SELECT name FROM sqlite_master WHERE type='table' AND name='note_documents'"
                    ).fetchone()
                )
                self.assertTrue(db.get_questions())
            legacy_review = db.get_exam_review(1, 1)
            self.assertEqual(legacy_review["answers"][0]["question_text"], "What is saved history?")
            self.assertEqual(legacy_review["answers"][0]["selected_answer"], "Second")
            self.assertEqual(legacy_review["answers"][0]["explanation"],
                             "This explanation predates the review feature.")
        finally:
            db.DB_PATH = test_database

    def test_questions_are_private_and_can_use_existing_result_pipeline(self):
        with db.connection() as conn:
            owner_id = conn.execute(
                "SELECT id FROM users WHERE email = ?",
                ("student@examgenius.local",),
            ).fetchone()["id"]
        success, _ = register_user("Other Student", "other@example.com", "password123")
        self.assertTrue(success)
        with db.connection() as conn:
            other_id = conn.execute(
                "SELECT id FROM users WHERE email = ?", ("other@example.com",)
            ).fetchone()["id"]

        subject = db.get_subjects()[0]
        topic = db.get_topics(subject["id"])[0]
        document = db.create_note_document(
            owner_id, "notes.pdf", "a" * 64, 500
        )
        repeated_document = db.create_note_document(
            owner_id, "renamed.pdf", "a" * 64, 500
        )
        self.assertEqual(document["id"], repeated_document["id"])
        generated = generate_grounded_questions(definition_notes(), 10, "Easy")[:1]
        questions = db.save_note_questions(
            owner_id,
            document["id"],
            topic["id"],
            generated,
        )
        repeated_questions = db.save_note_questions(
            owner_id,
            document["id"],
            topic["id"],
            generated,
        )
        self.assertEqual(questions[0]["id"], repeated_questions[0]["id"])
        with db.connection() as conn:
            saved_count = conn.execute(
                "SELECT COUNT(*) AS n FROM questions WHERE source_document_id = ?",
                (document["id"],),
            ).fetchone()["n"]
        self.assertEqual(saved_count, 1)
        self.assertEqual(len(db.get_note_questions(owner_id, document["id"])), 1)
        self.assertEqual(db.get_note_questions(other_id, document["id"]), [])
        self.assertNotIn(
            questions[0]["id"],
            [question["id"] for question in db.get_questions(active_only=False)],
        )

        other_exam = db.create_exam(other_id, "Private notes", 60, 0, 1)
        with self.assertRaisesRegex(ValueError, "do not belong"):
            db.submit_exam(
                other_id,
                other_exam,
                questions,
                {str(questions[0]["id"]): questions[0]["correct_option"]},
            )
        owner_exam = db.create_exam(owner_id, "Private notes", 60, 0, 1)
        result = db.submit_exam(
            owner_id,
            owner_exam,
            questions,
            {str(questions[0]["id"]): questions[0]["correct_option"]},
        )
        self.assertEqual(result["percentage"], 100)


if __name__ == "__main__":
    unittest.main()
