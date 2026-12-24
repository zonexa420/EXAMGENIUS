import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from core.security import hash_password
from models.records import ExamAnswerRecord, ExamReviewRecord, QuestionRecord


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("EXAMGENIUS_DB_PATH", PROJECT_ROOT / "database" / "examgenius.db"))


def _deployment_setting(name: str, default: str = "") -> str:
    value = os.environ.get(name)
    if value is not None:
        return value
    try:
        from streamlit import secrets

        return str(secrets.get(name, default))
    except FileNotFoundError:
        return default


@contextmanager
def connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def initialize_database():
    schema = """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL CHECK(length(trim(name)) BETWEEN 2 AND 80),
        email TEXT NOT NULL UNIQUE COLLATE NOCASE,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'student' CHECK(role IN ('student', 'admin')),
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS subjects (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL UNIQUE CHECK(length(trim(name)) BETWEEN 2 AND 80)
    );
    CREATE TABLE IF NOT EXISTS topics (
        id INTEGER PRIMARY KEY,
        subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
        name TEXT NOT NULL CHECK(length(trim(name)) BETWEEN 2 AND 100),
        UNIQUE(subject_id, name)
    );
    CREATE TABLE IF NOT EXISTS note_documents (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        filename TEXT NOT NULL,
        content_hash TEXT NOT NULL,
        extraction_status TEXT NOT NULL CHECK(extraction_status = 'extracted'),
        extracted_characters INTEGER NOT NULL CHECK(extracted_characters > 0),
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_id, content_hash)
    );
    CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY,
        topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE RESTRICT,
        question_text TEXT NOT NULL CHECK(length(trim(question_text)) >= 8),
        options_json TEXT NOT NULL,
        correct_option TEXT NOT NULL CHECK(correct_option IN ('A', 'B', 'C', 'D')),
        explanation TEXT NOT NULL CHECK(length(trim(explanation)) >= 3),
        difficulty TEXT NOT NULL CHECK(difficulty IN ('Easy', 'Medium', 'Hard')),
        active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0, 1)),
        source_document_id INTEGER REFERENCES note_documents(id) ON DELETE CASCADE,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS examinations (
        id INTEGER PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        title TEXT NOT NULL,
        started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        completed_at TEXT,
        duration_seconds INTEGER NOT NULL CHECK(duration_seconds > 0),
        negative_marking REAL NOT NULL DEFAULT 0 CHECK(negative_marking >= 0),
        total_questions INTEGER NOT NULL CHECK(total_questions > 0)
    );
    CREATE TABLE IF NOT EXISTS student_answers (
        id INTEGER PRIMARY KEY,
        examination_id INTEGER NOT NULL REFERENCES examinations(id) ON DELETE CASCADE,
        question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE RESTRICT,
        selected_option TEXT CHECK(selected_option IN ('A', 'B', 'C', 'D') OR selected_option IS NULL),
        is_correct INTEGER NOT NULL CHECK(is_correct IN (0, 1)),
        points REAL NOT NULL,
        question_text_snapshot TEXT,
        options_json_snapshot TEXT,
        correct_option_snapshot TEXT,
        explanation_snapshot TEXT,
        topic_name_snapshot TEXT,
        subject_name_snapshot TEXT,
        UNIQUE(examination_id, question_id)
    );
    CREATE TABLE IF NOT EXISTS results (
        id INTEGER PRIMARY KEY,
        examination_id INTEGER NOT NULL UNIQUE REFERENCES examinations(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        score REAL NOT NULL,
        max_score REAL NOT NULL CHECK(max_score > 0),
        percentage REAL NOT NULL CHECK(percentage BETWEEN 0 AND 100),
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS performance_history (
        id INTEGER PRIMARY KEY,
        result_id INTEGER NOT NULL REFERENCES results(id) ON DELETE CASCADE,
        topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE RESTRICT,
        correct_count INTEGER NOT NULL CHECK(correct_count >= 0),
        total_count INTEGER NOT NULL CHECK(total_count > 0),
        UNIQUE(result_id, topic_id)
    );
    CREATE INDEX IF NOT EXISTS idx_examinations_user ON examinations(user_id, completed_at);
    CREATE INDEX IF NOT EXISTS idx_questions_topic ON questions(topic_id, active, difficulty);
    """
    with connection() as conn:
        conn.executescript(schema)
        question_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(questions)")
        }
        if "source_document_id" not in question_columns:
            conn.execute(
                """ALTER TABLE questions ADD COLUMN source_document_id INTEGER
                   REFERENCES note_documents(id) ON DELETE CASCADE"""
            )
        answer_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(student_answers)")
        }
        snapshot_columns = (
            "question_text_snapshot",
            "options_json_snapshot",
            "correct_option_snapshot",
            "explanation_snapshot",
            "topic_name_snapshot",
            "subject_name_snapshot",
        )
        for column in snapshot_columns:
            if column not in answer_columns:
                conn.execute(f"ALTER TABLE student_answers ADD COLUMN {column} TEXT")
        conn.execute(
            """CREATE INDEX IF NOT EXISTS idx_questions_source_owner
               ON questions(source_document_id, topic_id, active, difficulty)"""
        )
        conn.execute(
            """CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_note_question
               ON questions(source_document_id, topic_id, difficulty, question_text)
               WHERE source_document_id IS NOT NULL"""
        )
        for name in ("Mathematics", "Science", "Computer Science"):
            conn.execute("INSERT OR IGNORE INTO subjects(name) VALUES (?)", (name,))
        topic_names = {
            "Mathematics": ("Algebra", "Geometry", "Probability"),
            "Science": ("Physics", "Biology", "Chemistry"),
            "Computer Science": ("Python Basics", "Data Structures", "Algorithms"),
        }
        for subject, topics in topic_names.items():
            subject_id = conn.execute(
                "SELECT id FROM subjects WHERE name = ?", (subject,)
            ).fetchone()["id"]
            for topic in topics:
                conn.execute(
                    "INSERT OR IGNORE INTO topics(subject_id, name) VALUES (?, ?)",
                    (subject_id, topic),
                )

        admin_email = _deployment_setting("EXAMGENIUS_ADMIN_EMAIL").strip()
        admin_password = _deployment_setting("EXAMGENIUS_ADMIN_PASSWORD")
        if bool(admin_email) != bool(admin_password):
            raise ValueError(
                "Set both EXAMGENIUS_ADMIN_EMAIL and EXAMGENIUS_ADMIN_PASSWORD "
                "to provision an administrator."
            )
        if admin_email:
            conn.execute(
                """INSERT OR IGNORE INTO users(name, email, password_hash, role)
                   VALUES (?, ?, ?, 'admin')""",
                (
                    _deployment_setting("EXAMGENIUS_ADMIN_NAME", "ExamGenius Admin"),
                    admin_email,
                    hash_password(admin_password),
                ),
            )
        if os.environ.get("EXAMGENIUS_DEMO_ACCOUNTS", "").casefold() in ("1", "true", "yes"):
            conn.execute(
                """INSERT OR IGNORE INTO users(name, email, password_hash, role)
                   VALUES (?, ?, ?, 'student')""",
                ("Demo Student", "student@examgenius.local", hash_password("Student123!")),
            )
        count = conn.execute("SELECT COUNT(*) AS n FROM questions").fetchone()["n"]
        if count == 0:
            _seed_questions(conn)
        from database.aktu_db import initialize_aktu_catalog

        initialize_aktu_catalog(conn)
        conn.execute(
            """UPDATE student_answers
               SET question_text_snapshot = COALESCE(
                       question_text_snapshot,
                       (SELECT question_text FROM questions WHERE id = student_answers.question_id)
                   ),
                   options_json_snapshot = COALESCE(
                       options_json_snapshot,
                       (SELECT options_json FROM questions WHERE id = student_answers.question_id)
                   ),
                   correct_option_snapshot = COALESCE(
                       correct_option_snapshot,
                       (SELECT correct_option FROM questions WHERE id = student_answers.question_id)
                   ),
                   explanation_snapshot = COALESCE(
                       explanation_snapshot,
                       (SELECT explanation FROM questions WHERE id = student_answers.question_id)
                   ),
                   topic_name_snapshot = COALESCE(
                       topic_name_snapshot,
                       (SELECT topics.name FROM questions
                        JOIN topics ON topics.id = questions.topic_id
                        WHERE questions.id = student_answers.question_id)
                   ),
                   subject_name_snapshot = COALESCE(
                       subject_name_snapshot,
                       (SELECT subjects.name FROM questions
                        JOIN topics ON topics.id = questions.topic_id
                        JOIN subjects ON subjects.id = topics.subject_id
                        WHERE questions.id = student_answers.question_id)
                   )
               WHERE question_text_snapshot IS NULL
                  OR options_json_snapshot IS NULL
                  OR correct_option_snapshot IS NULL
                  OR explanation_snapshot IS NULL
                  OR topic_name_snapshot IS NULL
                  OR subject_name_snapshot IS NULL"""
        )


def _seed_questions(conn):
    samples = [
        ("Algebra", "What is the value of x in 2x + 4 = 12?", ["2", "4", "6", "8"], "B", "Subtract 4 to get 2x = 8, then divide by 2.", "Easy"),
        ("Algebra", "Factor x² - 9.", ["(x - 3)(x + 3)", "(x - 9)(x + 1)", "(x - 3)²", "(x + 9)(x - 1)"], "A", "This is a difference of squares: a² - b² = (a-b)(a+b).", "Medium"),
        ("Algebra", "If f(x) = 2x² - 3x, what is f'(x)?", ["4x - 3", "2x - 3", "4x + 3", "2x² - 3"], "A", "Apply the power rule to each term: d(2x²)/dx = 4x and d(-3x)/dx = -3.", "Hard"),
        ("Geometry", "How many degrees are in the interior angles of a triangle?", ["90", "180", "270", "360"], "B", "The interior angles of every Euclidean triangle sum to 180 degrees.", "Easy"),
        ("Geometry", "A circle has radius 3. What is its area?", ["3π", "6π", "9π", "12π"], "C", "Area is πr², so π × 3² = 9π.", "Medium"),
        ("Probability", "A fair coin is flipped twice. What is the probability of two heads?", ["1/2", "1/3", "1/4", "3/4"], "C", "The four equally likely outcomes are HH, HT, TH, and TT.", "Easy"),
        ("Physics", "What is the SI unit of force?", ["Joule", "Watt", "Newton", "Pascal"], "C", "Force is measured in newtons (N), equivalent to kg·m/s².", "Easy"),
        ("Physics", "An object travels 100 m in 20 s. What is its average speed?", ["2 m/s", "5 m/s", "20 m/s", "50 m/s"], "B", "Average speed equals distance divided by time: 100 / 20 = 5 m/s.", "Medium"),
        ("Biology", "Which organelle is the primary site of photosynthesis?", ["Mitochondrion", "Nucleus", "Chloroplast", "Ribosome"], "C", "Chloroplasts contain chlorophyll and carry out photosynthesis in plant cells.", "Easy"),
        ("Chemistry", "What is the chemical symbol for sodium?", ["S", "So", "Na", "N"], "C", "Na comes from the Latin name natrium.", "Easy"),
        ("Python Basics", "Which Python type stores an ordered, mutable sequence?", ["tuple", "list", "set", "str"], "B", "Lists preserve order and can be changed after creation.", "Easy"),
        ("Python Basics", "What does len({'a': 1, 'b': 2}) return?", ["1", "2", "3", "An error"], "B", "len() on a dictionary returns the number of keys.", "Medium"),
        ("Data Structures", "Which structure follows FIFO order?", ["Stack", "Queue", "Tree", "Heap"], "B", "A queue is first-in, first-out (FIFO).", "Easy"),
        ("Algorithms", "What is the average time complexity of binary search on a sorted list?", ["O(1)", "O(log n)", "O(n)", "O(n log n)"], "B", "Binary search halves the remaining search interval at each step.", "Medium"),
        ("Geometry", "A right triangle has legs of lengths 5 and 12. What is the length of its hypotenuse?", ["11", "12", "13", "17"], "C", "By the Pythagorean theorem, c = √(5² + 12²) = √169 = 13.", "Hard"),
        ("Probability", "Two fair six-sided dice are rolled. What is the probability that their sum is 8?", ["5/36", "1/6", "7/36", "1/4"], "A", "The five ordered outcomes are (2,6), (3,5), (4,4), (5,3), and (6,2), out of 36.", "Hard"),
        ("Physics", "A 2 kg object accelerates at 3 m/s². What net force acts on it?", ["1.5 N", "5 N", "6 N", "9 N"], "C", "Newton's second law gives F = ma = 2 × 3 = 6 N.", "Hard"),
        ("Data Structures", "Which traversal of a binary search tree visits keys in nondecreasing order?", ["Preorder", "Inorder", "Postorder", "Level order"], "B", "Inorder traversal visits left subtree, node, then right subtree.", "Hard"),
        ("Algorithms", "A recurrence T(n) = 2T(n/2) + n has asymptotic complexity:", ["O(log n)", "O(n)", "O(n log n)", "O(n²)"], "C", "The Master Theorem gives Θ(n log n) because the combine work is n at each of log n levels.", "Hard"),
    ]
    for topic, text, options, correct, explanation, difficulty in samples:
        topic_row = conn.execute("SELECT id FROM topics WHERE name = ?", (topic,)).fetchone()
        if topic_row:
            conn.execute(
                """INSERT INTO questions
                   (topic_id, question_text, options_json, correct_option, explanation, difficulty)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (topic_row["id"], text, json.dumps(options), correct, explanation, difficulty),
            )


def get_subjects():
    with connection() as conn:
        return [dict(row) for row in conn.execute("SELECT * FROM subjects ORDER BY name")]


def get_topics(subject_id=None):
    with connection() as conn:
        if subject_id is None:
            rows = conn.execute(
                """SELECT topics.*, subjects.name AS subject_name FROM topics
                   JOIN subjects ON subjects.id = topics.subject_id ORDER BY subjects.name, topics.name"""
            )
        else:
            rows = conn.execute("SELECT * FROM topics WHERE subject_id = ? ORDER BY name", (subject_id,))
        return [dict(row) for row in rows]


def get_questions(
    subject_id=None, topic_id=None, difficulty=None, active_only=True
) -> list[QuestionRecord]:
    clauses, params = ["questions.source_document_id IS NULL"], []
    if subject_id is not None:
        clauses.append("subjects.id = ?")
        params.append(subject_id)
    if topic_id is not None:
        clauses.append("topics.id = ?")
        params.append(topic_id)
    if difficulty:
        clauses.append("questions.difficulty = ?")
        params.append(difficulty)
    if active_only:
        clauses.append("questions.active = 1")
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    query = f"""SELECT questions.*, topics.name AS topic_name, subjects.name AS subject_name
                FROM questions JOIN topics ON topics.id = questions.topic_id
                JOIN subjects ON subjects.id = topics.subject_id{where}
                ORDER BY questions.id"""
    with connection() as conn:
        rows = conn.execute(query, params)
        result: list[QuestionRecord] = []
        for row in rows:
            item = dict(row)
            item["options"] = json.loads(item.pop("options_json"))
            result.append(item)
        return result


def create_note_document(user_id, filename, content_hash, extracted_characters):
    with connection() as conn:
        conn.execute(
            """INSERT OR IGNORE INTO note_documents
               (user_id, filename, content_hash, extraction_status, extracted_characters)
               VALUES (?, ?, ?, 'extracted', ?)""",
            (user_id, filename, content_hash, extracted_characters),
        )
        row = conn.execute(
            """SELECT id, filename, extraction_status, extracted_characters
               FROM note_documents WHERE user_id = ? AND content_hash = ?""",
            (user_id, content_hash),
        ).fetchone()
        return dict(row)


def save_note_questions(user_id, document_id, topic_id, questions):
    with connection() as conn:
        document = conn.execute(
            "SELECT id FROM note_documents WHERE id = ? AND user_id = ?",
            (document_id, user_id),
        ).fetchone()
        if not document:
            raise ValueError("This notes document does not belong to your account.")
        if not questions:
            raise ValueError("At least one generated question is required.")
        topic = conn.execute(
            """SELECT topics.name AS topic_name, subjects.name AS subject_name
               FROM topics JOIN subjects ON subjects.id = topics.subject_id
               WHERE topics.id = ?""",
            (topic_id,),
        ).fetchone()
        if not topic:
            raise ValueError("Choose a valid topic before saving notes questions.")
        rows = []
        for question in questions:
            options = question.get("options", [])
            if len(options) != 4 or len({item.casefold() for item in options}) != 4:
                raise ValueError("Each notes question must have four distinct options.")
            if question.get("correct_option") not in ("A", "B", "C", "D"):
                raise ValueError("Each notes question must have one correct option.")
            existing = conn.execute(
                """SELECT questions.*, topics.name AS topic_name,
                          subjects.name AS subject_name
                   FROM questions JOIN topics ON topics.id = questions.topic_id
                   JOIN subjects ON subjects.id = topics.subject_id
                   WHERE questions.source_document_id = ? AND questions.topic_id = ?
                     AND questions.difficulty = ? AND questions.question_text = ?""",
                (
                    document_id,
                    topic_id,
                    question["difficulty"],
                    question["question_text"],
                ),
            ).fetchone()
            if existing:
                item = dict(existing)
                item["options"] = json.loads(item.pop("options_json"))
                rows.append(item)
                continue
            cursor = conn.execute(
                """INSERT INTO questions
                   (topic_id, question_text, options_json, correct_option, explanation,
                    difficulty, source_document_id)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    topic_id,
                    question["question_text"],
                    json.dumps(options),
                    question["correct_option"],
                    question["explanation"],
                    question["difficulty"],
                    document_id,
                ),
            )
            item = dict(question)
            item["id"] = cursor.lastrowid
            item["topic_id"] = topic_id
            item["source_document_id"] = document_id
            item["topic_name"] = topic["topic_name"]
            item["subject_name"] = topic["subject_name"]
            rows.append(item)
        return rows


def get_note_questions(user_id, document_id, topic_id=None, difficulty=None):
    clauses = ["note_documents.user_id = ?", "questions.source_document_id = ?"]
    params = [user_id, document_id]
    if topic_id is not None:
        clauses.append("questions.topic_id = ?")
        params.append(topic_id)
    if difficulty:
        clauses.append("questions.difficulty = ?")
        params.append(difficulty)
    query = f"""SELECT questions.*, topics.name AS topic_name, subjects.name AS subject_name
                FROM questions JOIN note_documents
                  ON note_documents.id = questions.source_document_id
                JOIN topics ON topics.id = questions.topic_id
                JOIN subjects ON subjects.id = topics.subject_id
                WHERE {" AND ".join(clauses)}
                ORDER BY questions.id"""
    with connection() as conn:
        result = []
        for row in conn.execute(query, params):
            item = dict(row)
            item["options"] = json.loads(item.pop("options_json"))
            result.append(item)
        return result


def save_question(topic_id, question_text, options, correct_option, explanation, difficulty, question_id=None):
    if len(options) != 4 or any(not option.strip() for option in options):
        raise ValueError("Provide four non-empty answer options.")
    values = (topic_id, question_text.strip(), json.dumps(options), correct_option, explanation.strip(), difficulty)
    with connection() as conn:
        if question_id:
            conn.execute(
                """UPDATE questions SET topic_id=?, question_text=?, options_json=?, correct_option=?,
                   explanation=?, difficulty=? WHERE id=?""",
                values + (question_id,),
            )
        else:
            conn.execute(
                """INSERT INTO questions(topic_id, question_text, options_json, correct_option, explanation, difficulty)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                values,
            )


def delete_question(question_id):
    with connection() as conn:
        conn.execute("DELETE FROM questions WHERE id = ?", (question_id,))


def add_subject(name):
    with connection() as conn:
        conn.execute("INSERT INTO subjects(name) VALUES (?)", (name.strip(),))


def add_topic(subject_id, name):
    with connection() as conn:
        conn.execute("INSERT INTO topics(subject_id, name) VALUES (?, ?)", (subject_id, name.strip()))


def get_students():
    with connection() as conn:
        return [
            dict(row)
            for row in conn.execute(
                """SELECT users.id, users.name, users.email, users.created_at,
                   COUNT(results.id) AS exam_count,
                   ROUND(AVG(results.percentage), 1) AS average_percentage
                   FROM users LEFT JOIN results ON results.user_id = users.id
                   WHERE users.role = 'student' GROUP BY users.id ORDER BY users.name"""
            )
        ]


def get_admin_statistics():
    with connection() as conn:
        return {
            "students": conn.execute("SELECT COUNT(*) FROM users WHERE role='student'").fetchone()[0],
            "questions": conn.execute("SELECT COUNT(*) FROM questions WHERE active=1").fetchone()[0],
            "exams": conn.execute("SELECT COUNT(*) FROM results").fetchone()[0],
            "average": conn.execute("SELECT AVG(percentage) FROM results").fetchone()[0] or 0,
        }


def get_admin_exam_history():
    with connection() as conn:
        return [
            dict(row)
            for row in conn.execute(
                """SELECT examinations.id, users.name AS student, users.email,
                   examinations.title, examinations.started_at, examinations.completed_at,
                   examinations.total_questions, examinations.duration_seconds,
                   COUNT(student_answers.id) AS answered_count,
                   results.score, results.max_score, results.percentage
                   FROM examinations
                   JOIN users ON users.id = examinations.user_id
                   LEFT JOIN student_answers ON student_answers.examination_id = examinations.id
                   LEFT JOIN results ON results.examination_id = examinations.id
                   GROUP BY examinations.id
                   ORDER BY examinations.started_at DESC, examinations.id DESC"""
            )
        ]


def get_exam_history(user_id):
    with connection() as conn:
        return [
            dict(row)
            for row in conn.execute(
                """SELECT examinations.id, examinations.title, examinations.completed_at,
                   examinations.total_questions, results.score, results.max_score, results.percentage
                   FROM results JOIN examinations ON examinations.id = results.examination_id
                   WHERE results.user_id = ? ORDER BY results.created_at, results.id""",
                (user_id,),
            )
        ]


def get_exam_review(user_id: int, exam_id: int) -> ExamReviewRecord:
    with connection() as conn:
        exam = conn.execute(
            """SELECT examinations.id, examinations.title, examinations.completed_at,
                      examinations.total_questions, results.score, results.max_score,
                      results.percentage
               FROM examinations
               JOIN results ON results.examination_id = examinations.id
                            AND results.user_id = examinations.user_id
               WHERE examinations.id = ? AND examinations.user_id = ?
                 AND examinations.completed_at IS NOT NULL""",
            (exam_id, user_id),
        ).fetchone()
        if not exam:
            raise ValueError("That completed exam was not found for this account.")

        rows = conn.execute(
            """SELECT student_answers.question_id, student_answers.selected_option,
                      student_answers.is_correct,
                      COALESCE(student_answers.question_text_snapshot, questions.question_text)
                          AS question_text,
                      COALESCE(student_answers.options_json_snapshot, questions.options_json)
                          AS options_json,
                      COALESCE(student_answers.correct_option_snapshot, questions.correct_option)
                          AS correct_option,
                      COALESCE(student_answers.explanation_snapshot, questions.explanation)
                          AS explanation,
                      COALESCE(student_answers.topic_name_snapshot, topics.name) AS topic_name,
                      COALESCE(student_answers.subject_name_snapshot, subjects.name) AS subject_name
               FROM student_answers
               JOIN questions ON questions.id = student_answers.question_id
               JOIN topics ON topics.id = questions.topic_id
               JOIN subjects ON subjects.id = topics.subject_id
               WHERE student_answers.examination_id = ?
               ORDER BY student_answers.id""",
            (exam_id,),
        ).fetchall()
        if len(rows) != exam["total_questions"]:
            raise ValueError(
                "The saved answer count does not match this exam. "
                "Some historical attempt data may be incomplete."
            )

        answers: list[ExamAnswerRecord] = []
        for index, row in enumerate(rows, start=1):
            try:
                options = json.loads(row["options_json"])
            except (TypeError, json.JSONDecodeError) as error:
                raise ValueError(
                    f"Saved options for question {index} could not be read."
                ) from error
            if (
                not isinstance(options, list)
                or len(options) != 4
                or any(not isinstance(option, str) for option in options)
            ):
                raise ValueError(f"Saved options for question {index} are invalid.")
            correct_option = row["correct_option"]
            selected_option = row["selected_option"]
            if correct_option not in ("A", "B", "C", "D"):
                raise ValueError(f"Saved correct answer for question {index} is invalid.")
            if selected_option is not None and selected_option not in ("A", "B", "C", "D"):
                raise ValueError(f"Saved student answer for question {index} is invalid.")
            correct_index = "ABCD".index(correct_option)
            selected_index = (
                "ABCD".index(selected_option) if selected_option is not None else None
            )
            answers.append(
                {
                    "question_id": row["question_id"],
                    "question_text": row["question_text"],
                    "topic_name": row["topic_name"],
                    "subject_name": row["subject_name"],
                    "selected_option": selected_option,
                    "selected_answer": (
                        options[selected_index] if selected_index is not None else None
                    ),
                    "correct_option": correct_option,
                    "correct_answer": options[correct_index],
                    "is_correct": bool(row["is_correct"]),
                    "explanation": row["explanation"],
                    "options": [
                        {
                            "key": key,
                            "text": option,
                            "is_correct": key == correct_option,
                            "is_selected": key == selected_option,
                        }
                        for key, option in zip("ABCD", options)
                    ],
                }
            )

        correct_count = sum(answer["is_correct"] for answer in answers)
        incorrect_count = sum(
            answer["selected_option"] is not None and not answer["is_correct"]
            for answer in answers
        )
        return {
            **dict(exam),
            "correct_count": correct_count,
            "incorrect_count": incorrect_count,
            "unanswered_count": len(answers) - correct_count - incorrect_count,
            "answers": answers,
        }


def get_user_summary(user_id):
    with connection() as conn:
        row = conn.execute(
            """SELECT
               (SELECT COUNT(*) FROM results WHERE user_id = users.id) AS exam_count,
               COALESCE(
                   (SELECT AVG(percentage) FROM results WHERE user_id = users.id), 0
               ) AS average_percentage,
               (SELECT COUNT(*) FROM student_answers
                JOIN examinations ON examinations.id = student_answers.examination_id
                WHERE examinations.user_id = users.id
                  AND student_answers.selected_option IS NOT NULL) AS questions_answered
               FROM users WHERE users.id = ?""",
            (user_id,),
        ).fetchone()
        return dict(row)


def create_exam(user_id, title, duration_seconds, negative_marking, total_questions):
    with connection() as conn:
        cursor = conn.execute(
            """INSERT INTO examinations(user_id, title, duration_seconds, negative_marking, total_questions)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, title, duration_seconds, negative_marking, total_questions),
        )
        return cursor.lastrowid


def submit_exam(user_id, exam_id, questions, answers):
    score = 0.0
    topic_totals = {}
    with connection() as conn:
        exam = conn.execute(
            "SELECT id FROM examinations WHERE id=? AND user_id=? AND completed_at IS NULL",
            (exam_id, user_id),
        ).fetchone()
        if not exam:
            raise ValueError("This exam was already submitted or does not belong to this account.")
        question_ids = [question["id"] for question in questions]
        if not question_ids or len(question_ids) != len(set(question_ids)):
            raise ValueError("An exam must contain distinct questions.")
        placeholders = ",".join("?" for _ in question_ids)
        stored_questions = conn.execute(
            f"""SELECT questions.id, questions.source_document_id, note_documents.user_id AS owner_id
                FROM questions LEFT JOIN note_documents
                  ON note_documents.id = questions.source_document_id
                WHERE questions.id IN ({placeholders})""",
            question_ids,
        ).fetchall()
        if len(stored_questions) != len(question_ids):
            raise ValueError("One or more exam questions no longer exist.")
        if any(
            question["source_document_id"] is not None
            and question["owner_id"] != user_id
            for question in stored_questions
        ):
            raise ValueError("One or more notes questions do not belong to this account.")
        negative_marking = conn.execute(
            "SELECT negative_marking FROM examinations WHERE id=?", (exam_id,)
        ).fetchone()["negative_marking"]
        for question in questions:
            selected = answers.get(str(question["id"]))
            correct = selected == question["correct_option"]
            points = 1.0 if correct else (-negative_marking if selected else 0.0)
            score += points
            conn.execute(
                """INSERT INTO student_answers(
                       examination_id, question_id, selected_option, is_correct, points,
                       question_text_snapshot, options_json_snapshot, correct_option_snapshot,
                       explanation_snapshot, topic_name_snapshot, subject_name_snapshot
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    exam_id,
                    question["id"],
                    selected,
                    int(correct),
                    points,
                    question["question_text"],
                    json.dumps(question["options"]),
                    question["correct_option"],
                    question["explanation"],
                    question.get("topic_name"),
                    question.get("subject_name"),
                ),
            )
            topic = topic_totals.setdefault(
                question["topic_id"], {"correct": 0, "total": 0}
            )
            topic["correct"] += int(correct)
            topic["total"] += 1
        completed = conn.execute(
            "UPDATE examinations SET completed_at=CURRENT_TIMESTAMP WHERE id=? AND user_id=? AND completed_at IS NULL",
            (exam_id, user_id),
        )
        if completed.rowcount != 1:
            raise ValueError("This exam could not be finalized.")
        max_score = float(len(questions))
        percentage = max(0.0, min(100.0, score / max_score * 100))
        cursor = conn.execute(
            """INSERT INTO results(examination_id, user_id, score, max_score, percentage)
               VALUES (?, ?, ?, ?, ?)""",
            (exam_id, user_id, score, max_score, percentage),
        )
        result_id = cursor.lastrowid
        for topic_id, counts in topic_totals.items():
            conn.execute(
                """INSERT INTO performance_history(result_id, topic_id, correct_count, total_count)
                   VALUES (?, ?, ?, ?)""",
                (result_id, topic_id, counts["correct"], counts["total"]),
            )
        return {
            "score": score,
            "max_score": max_score,
            "percentage": percentage,
            "answers": [
                {
                    "question": q["question_text"],
                    "selected": answers.get(str(q["id"])),
                    "correct": q["correct_option"],
                    "explanation": q["explanation"],
                }
                for q in questions
            ],
        }


def get_topic_results(user_id):
    with connection() as conn:
        return [
            dict(row)
            for row in conn.execute(
                """SELECT topics.name AS topic, SUM(performance_history.correct_count) AS correct,
                   SUM(performance_history.total_count) AS total
                   FROM performance_history
                   JOIN results ON results.id = performance_history.result_id
                   JOIN topics ON topics.id = performance_history.topic_id
                   WHERE results.user_id = ?
                   GROUP BY topics.id ORDER BY topics.name""",
                (user_id,),
            )
        ]


def get_subject_results(user_id):
    with connection() as conn:
        return [
            dict(row)
            for row in conn.execute(
                """SELECT subjects.name AS subject,
                   SUM(performance_history.correct_count) AS correct,
                   SUM(performance_history.total_count) AS total,
                   ROUND(
                       100.0 * SUM(performance_history.correct_count) /
                       NULLIF(SUM(performance_history.total_count), 0), 1
                   ) AS accuracy
                   FROM performance_history
                   JOIN results ON results.id = performance_history.result_id
                   JOIN topics ON topics.id = performance_history.topic_id
                   JOIN subjects ON subjects.id = topics.subject_id
                   WHERE results.user_id = ?
                   GROUP BY subjects.id ORDER BY subjects.name""",
                (user_id,),
            )
        ]


def get_global_exam_statistics():
    with connection() as conn:
        return [
            dict(row)
            for row in conn.execute(
                """SELECT subjects.name AS subject, COUNT(*) AS exams,
                   ROUND(AVG(subject_exam.percentage), 1) AS average_percentage
                   FROM (
                       SELECT DISTINCT results.id, results.percentage, subjects.id AS subject_id
                       FROM results
                       JOIN examinations ON examinations.id = results.examination_id
                       JOIN student_answers ON student_answers.examination_id = examinations.id
                       JOIN questions ON questions.id = student_answers.question_id
                       JOIN topics ON topics.id = questions.topic_id
                       JOIN subjects ON subjects.id = topics.subject_id
                   ) AS subject_exam
                   JOIN subjects ON subjects.id = subject_exam.subject_id
                   GROUP BY subjects.id ORDER BY subjects.name"""
            )
        ]
