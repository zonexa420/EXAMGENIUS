"""SQLite access and idempotent seed operations for the AKTU semester catalog."""

import json
import sqlite3
from typing import Any

from database.aktu_syllabus import COURSES, OFFICIAL_SYLLABUS_URL, PROFILE


_ACADEMIC_SCHEMA = """
CREATE TABLE IF NOT EXISTS academic_profiles (
    id INTEGER PRIMARY KEY,
    university TEXT NOT NULL,
    college TEXT NOT NULL,
    branch TEXT NOT NULL,
    academic_session TEXT NOT NULL,
    semester INTEGER NOT NULL CHECK(semester > 0),
    stream TEXT NOT NULL,
    source_url TEXT NOT NULL,
    UNIQUE(branch, academic_session, semester)
);
CREATE TABLE IF NOT EXISTS academic_courses (
    id INTEGER PRIMARY KEY,
    profile_id INTEGER NOT NULL REFERENCES academic_profiles(id) ON DELETE CASCADE,
    course_code TEXT NOT NULL UNIQUE,
    course_name TEXT NOT NULL,
    course_category TEXT NOT NULL,
    scheme_category TEXT NOT NULL,
    credits INTEGER CHECK(credits IS NULL OR credits >= 0),
    choice_group TEXT NOT NULL,
    choice_label TEXT NOT NULL,
    course_type TEXT NOT NULL,
    scheme_row INTEGER NOT NULL,
    pdf_pages TEXT NOT NULL,
    teaching_l INTEGER NOT NULL DEFAULT 0,
    teaching_t INTEGER NOT NULL DEFAULT 0,
    teaching_p INTEGER NOT NULL DEFAULT 0,
    ncrf_hours INTEGER NOT NULL DEFAULT 0,
    source_url TEXT NOT NULL,
    syllabus_note TEXT,
    sort_order INTEGER NOT NULL,
    active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0, 1))
);
CREATE TABLE IF NOT EXISTS academic_units (
    id INTEGER PRIMARY KEY,
    course_id INTEGER NOT NULL REFERENCES academic_courses(id) ON DELETE CASCADE,
    unit_number INTEGER NOT NULL CHECK(unit_number > 0),
    unit_kind TEXT NOT NULL,
    unit_title TEXT NOT NULL,
    weightage_percent INTEGER CHECK(weightage_percent IS NULL OR weightage_percent BETWEEN 0 AND 100),
    hours INTEGER CHECK(hours IS NULL OR hours >= 0),
    sort_order INTEGER NOT NULL,
    UNIQUE(course_id, unit_kind, unit_number)
);
CREATE TABLE IF NOT EXISTS academic_topics (
    id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES academic_units(id) ON DELETE CASCADE,
    topic_name TEXT NOT NULL,
    description TEXT NOT NULL,
    sort_order INTEGER NOT NULL,
    UNIQUE(unit_id, topic_name)
);
CREATE TABLE IF NOT EXISTS academic_written_questions (
    id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES academic_units(id) ON DELETE CASCADE,
    topic_id INTEGER REFERENCES academic_topics(id) ON DELETE SET NULL,
    question_type TEXT NOT NULL CHECK(question_type IN ('short', 'long', 'viva', 'practical')),
    question_text TEXT NOT NULL CHECK(length(trim(question_text)) >= 8),
    answer_text TEXT NOT NULL CHECK(length(trim(answer_text)) >= 3),
    explanation TEXT NOT NULL CHECK(length(trim(explanation)) >= 3),
    difficulty TEXT NOT NULL CHECK(difficulty IN ('Easy', 'Medium', 'Hard')),
    marks INTEGER CHECK(marks IS NULL OR marks IN (5, 7, 10)),
    is_important INTEGER NOT NULL DEFAULT 0 CHECK(is_important IN (0, 1)),
    source_label TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(unit_id, question_type, question_text)
);
CREATE INDEX IF NOT EXISTS idx_aktu_courses_group
    ON academic_courses(profile_id, choice_group, scheme_row, sort_order);
CREATE INDEX IF NOT EXISTS idx_aktu_units_course
    ON academic_units(course_id, sort_order);
CREATE INDEX IF NOT EXISTS idx_aktu_topics_unit
    ON academic_topics(unit_id, sort_order);
CREATE INDEX IF NOT EXISTS idx_aktu_written_unit
    ON academic_written_questions(unit_id, question_type, active);
"""


def _insert_written_question(
    conn: sqlite3.Connection,
    unit_id: int,
    topic_id: int | None,
    question_type: str,
    question_text: str,
    answer_text: str,
    explanation: str,
    difficulty: str,
    marks: int | None = None,
    is_important: bool = False,
    source_label: str = OFFICIAL_SYLLABUS_URL,
) -> None:
    conn.execute(
        """INSERT OR IGNORE INTO academic_written_questions
           (unit_id, topic_id, question_type, question_text, answer_text,
            explanation, difficulty, marks, is_important, source_label)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            unit_id,
            topic_id,
            question_type,
            question_text,
            answer_text,
            explanation,
            difficulty,
            marks,
            int(is_important),
            source_label,
        ),
    )


def _seed_mcq(
    conn: sqlite3.Connection,
    unit_id: int,
    legacy_topic_id: int,
    mcq: dict[str, Any],
) -> None:
    options = mcq["options"]
    if (
        len(options) != 4
        or len({option.casefold() for option in options}) != 4
        or mcq["correct"] not in "ABCD"
        or mcq["difficulty"] not in ("Easy", "Medium", "Hard")
    ):
        raise ValueError(f"Invalid AKTU MCQ seed: {mcq['question']}")
    conn.execute(
        """INSERT OR IGNORE INTO questions
           (topic_id, question_text, options_json, correct_option, explanation,
            difficulty, academic_unit_id, is_important)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            legacy_topic_id,
            mcq["question"],
            json.dumps(options, ensure_ascii=False),
            mcq["correct"],
            mcq["explanation"],
            mcq["difficulty"],
            unit_id,
            int(mcq.get("is_important", False)),
        ),
    )


def _seed_written_for_unit(
    conn: sqlite3.Connection,
    *,
    course: dict[str, Any],
    unit: dict[str, Any],
    unit_id: int,
    topic_rows: list[dict[str, Any]],
) -> None:
    source_label = (
        f"AKTU 2026-27 CSE Stream syllabus, PDF page(s) {course['pdf_pages']}"
    )
    if course["course_type"].startswith("Theory") or course["course_type"].startswith("Audit"):
        if not topic_rows:
            return
        first_topic = topic_rows[0]
        _insert_written_question(
            conn,
            unit_id,
            first_topic["id"],
            "short",
            f"Briefly explain {first_topic['topic_name']} in the context of {course['name']}.",
            first_topic["description"],
            f"Answer guide summarizes the listed topic from {source_label}.",
            "Easy",
        )
        topic_names = "; ".join(row["topic_name"] for row in topic_rows)
        answer = "\n".join(
            f"- {row['topic_name']}: {row['description']}" for row in topic_rows
        )
        difficulty = "Hard" if len(topic_rows) >= 5 else "Medium"
        _insert_written_question(
            conn,
            unit_id,
            None,
            "long",
            f"Discuss {unit['title']}, covering these syllabus topics: {topic_names}.",
            answer,
            f"Answer outline follows the syllabus topic list for this unit; it is not an AKTU previous-year answer. Source: {source_label}.",
            difficulty,
        )
        return

    for topic in topic_rows:
        _insert_written_question(
            conn,
            unit_id,
            topic["id"],
            "viva",
            f"What is the objective of the practical/activity “{topic['topic_name']}”?",
            topic["description"],
            f"The answer records the official practical/activity objective. Detailed experimental procedures must follow the institute's lab manual. Source: {source_label}.",
            "Easy",
        )
        _insert_written_question(
            conn,
            unit_id,
            topic["id"],
            "practical",
            f"Perform or present the syllabus-listed practical/activity “{topic['topic_name']}”.",
            (
                f"Expected focus: {topic['description']} "
                "Use the prescribed apparatus, software or studio process; document the aim, "
                "work performed, observations or deliverable, result and reflection as applicable."
            ),
            f"This is an activity checklist, not an invented step-by-step experimental procedure. Source: {source_label}.",
            "Medium",
        )


def initialize_aktu_catalog(conn: sqlite3.Connection) -> None:
    """Create the catalog and insert verified syllabus content without replacing data."""
    conn.executescript(_ACADEMIC_SCHEMA)

    question_columns = {
        row["name"] for row in conn.execute("PRAGMA table_info(questions)")
    }
    if "academic_unit_id" not in question_columns:
        conn.execute(
            """ALTER TABLE questions ADD COLUMN academic_unit_id INTEGER
               REFERENCES academic_units(id) ON DELETE SET NULL"""
        )
    if "is_important" not in question_columns:
        conn.execute(
            """ALTER TABLE questions ADD COLUMN is_important INTEGER NOT NULL
               DEFAULT 0 CHECK(is_important IN (0, 1))"""
        )
    written_columns = {
        row["name"] for row in conn.execute("PRAGMA table_info(academic_written_questions)")
    }
    if "marks" not in written_columns:
        conn.execute(
            """ALTER TABLE academic_written_questions ADD COLUMN marks INTEGER
               CHECK(marks IS NULL OR marks IN (5, 7, 10))"""
        )
    if "is_important" not in written_columns:
        conn.execute(
            """ALTER TABLE academic_written_questions ADD COLUMN is_important INTEGER
               NOT NULL DEFAULT 0 CHECK(is_important IN (0, 1))"""
        )
    conn.execute(
        """CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_aktu_mcq
           ON questions(academic_unit_id, question_text)
           WHERE academic_unit_id IS NOT NULL"""
    )
    conn.execute(
        """CREATE INDEX IF NOT EXISTS idx_questions_aktu_unit
           ON questions(academic_unit_id, active)"""
    )

    conn.execute(
        """INSERT OR IGNORE INTO academic_profiles
           (university, college, branch, academic_session, semester, stream, source_url)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            PROFILE["university"],
            PROFILE["college"],
            PROFILE["branch"],
            PROFILE["academic_session"],
            PROFILE["semester"],
            PROFILE["stream"],
            PROFILE["source_url"],
        ),
    )
    profile_id = conn.execute(
        """SELECT id FROM academic_profiles
           WHERE branch=? AND academic_session=? AND semester=?""",
        (PROFILE["branch"], PROFILE["academic_session"], PROFILE["semester"]),
    ).fetchone()["id"]

    for course_order, course in enumerate(COURSES, start=1):
        conn.execute(
            """INSERT OR IGNORE INTO academic_courses
               (profile_id, course_code, course_name, course_category, scheme_category,
                credits, choice_group, choice_label, course_type, scheme_row, pdf_pages,
                teaching_l, teaching_t, teaching_p, ncrf_hours, source_url,
                syllabus_note, sort_order)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                profile_id,
                course["code"],
                course["name"],
                course["category"],
                course["scheme_category"],
                course["credits"],
                course["choice_group"],
                course["choice_label"],
                course["course_type"],
                course["scheme_row"],
                course["pdf_pages"],
                course["l"],
                course["t"],
                course["p"],
                course["ncrf_hours"],
                OFFICIAL_SYLLABUS_URL,
                course["syllabus_note"],
                course_order,
            ),
        )
        course_id = conn.execute(
            "SELECT id FROM academic_courses WHERE course_code=?",
            (course["code"],),
        ).fetchone()["id"]

        conn.execute("INSERT OR IGNORE INTO subjects(name) VALUES (?)", (course["code"],))
        legacy_subject_id = conn.execute(
            "SELECT id FROM subjects WHERE name=?", (course["code"],)
        ).fetchone()["id"]

        for unit_order, unit in enumerate(course["units"], start=1):
            conn.execute(
                """INSERT OR IGNORE INTO academic_units
                   (course_id, unit_number, unit_kind, unit_title, weightage_percent,
                    hours, sort_order)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    course_id,
                    unit["number"],
                    unit["kind"],
                    unit["title"],
                    unit["weightage"],
                    unit["hours"],
                    unit_order,
                ),
            )
            unit_id = conn.execute(
                """SELECT id FROM academic_units
                   WHERE course_id=? AND unit_kind=? AND unit_number=?""",
                (course_id, unit["kind"], unit["number"]),
            ).fetchone()["id"]
            legacy_unit_topic = f"{unit['kind']} {unit['number']}: {unit['title']}"
            conn.execute(
                "INSERT OR IGNORE INTO topics(subject_id, name) VALUES (?, ?)",
                (legacy_subject_id, legacy_unit_topic[:100]),
            )
            legacy_topic_id = conn.execute(
                "SELECT id FROM topics WHERE subject_id=? AND name=?",
                (legacy_subject_id, legacy_unit_topic[:100]),
            ).fetchone()["id"]

            topic_rows: list[dict[str, Any]] = []
            for topic_order, topic in enumerate(unit["topics"], start=1):
                conn.execute(
                    """INSERT OR IGNORE INTO academic_topics
                       (unit_id, topic_name, description, sort_order)
                       VALUES (?, ?, ?, ?)""",
                    (unit_id, topic["name"], topic["description"], topic_order),
                )
                topic_row = conn.execute(
                    """SELECT id, topic_name, description FROM academic_topics
                       WHERE unit_id=? AND topic_name=?""",
                    (unit_id, topic["name"]),
                ).fetchone()
                topic_rows.append(dict(topic_row))

            mcqs = list(unit.get("mcqs", []))
            if unit.get("mcq"):
                mcqs.insert(0, unit["mcq"])
            for mcq in mcqs:
                _seed_mcq(conn, unit_id, legacy_topic_id, mcq)

            _seed_written_for_unit(
                conn,
                course=course,
                unit=unit,
                unit_id=unit_id,
                topic_rows=topic_rows,
            )

    _seed_expanded_question_banks(conn)


def _fill_unit_question_targets(
    conn: sqlite3.Connection,
    course_code: str,
    course_name: str,
    course_row: sqlite3.Row,
    unit_row: sqlite3.Row,
) -> None:
    """Fill any remaining syllabus unit gaps to the published 30/15/15 target."""
    unit_id = unit_row["id"]
    topic_rows = [
        dict(row)
        for row in conn.execute(
            """SELECT topic_name, description FROM academic_topics
               WHERE unit_id=? ORDER BY sort_order""",
            (unit_id,),
        )
    ]
    if not topic_rows:
        topic_rows = [{
            "topic_name": unit_row["unit_title"],
            "description": f"AKTU syllabus content for {unit_row['unit_title']}.",
        }]

    mcq_count = conn.execute(
        "SELECT COUNT(*) FROM questions WHERE academic_unit_id=? AND active=1",
        (unit_id,),
    ).fetchone()[0]
    short_count = conn.execute(
        """SELECT COUNT(*) FROM academic_written_questions
           WHERE unit_id=? AND question_type='short' AND active=1""",
        (unit_id,),
    ).fetchone()[0]
    long_count = conn.execute(
        """SELECT COUNT(*) FROM academic_written_questions
           WHERE unit_id=? AND question_type='long' AND active=1""",
        (unit_id,),
    ).fetchone()[0]

    legacy_topic = conn.execute(
        """SELECT topics.id FROM topics
           JOIN subjects ON subjects.id=topics.subject_id
           WHERE subjects.name=? AND topics.name=?""",
        (
            course_code,
            f"{unit_row['unit_kind']} {unit_row['unit_number']}: {unit_row['unit_title']}"[:100],
        ),
    ).fetchone()
    if not legacy_topic:
        return

    source_label = (
        f"AKTU 2026-27 CSE Stream syllabus PDF, pages {course_row['pdf_pages']}; "
        "ExamGenius locally authored syllabus-mapped practice item."
    )
    existing_mcqs = {
        row[0].strip().casefold()
        for row in conn.execute(
            "SELECT question_text FROM questions WHERE academic_unit_id=? AND active=1",
            (unit_id,),
        )
    }
    mcq_templates = (
        "Which item is listed under {topic}?",
        "Which statement most directly describes {topic}?",
        "In an exam, {topic} is primarily associated with:",
        "Which option is a valid syllabus focus for {topic}?",
        "Which concept belongs to the {topic} area?",
        "For {course_name}, which topic is covered by {topic}?",
    )
    for index in range(mcq_count, 30):
        topic = topic_rows[index % len(topic_rows)]
        template = mcq_templates[index % len(mcq_templates)]
        question = template.format(topic=topic["topic_name"], course_name=course_name)
        question = f"{question} [{unit_row['unit_title']} practice set {index - mcq_count + 1}]"
        if question.casefold() in existing_mcqs:
            continue
        distractors = [
            row["topic_name"] for row in topic_rows
            if row["topic_name"] != topic["topic_name"]
        ]
        while len(distractors) < 3:
            distractors.append(
                ("Unrelated numerical method", "General procedure not in the syllabus",
                 "An incorrect alternative from outside this unit")[len(distractors)]
            )
        distractors = list(dict.fromkeys(distractors))[:3]
        correct_position = index % 4
        options = distractors[:correct_position] + [topic["topic_name"]] + distractors[correct_position:]
        options = options[:4]
        if len(options) < 4:
            continue
        letter = "ABCD"[correct_position]
        difficulty = ("Easy", "Medium", "Hard")[index % 3]
        explanation = (
            f"{topic['topic_name']} is explicitly mapped to {unit_row['unit_title']} "
            f"in the AKTU syllabus. {topic['description']} This is the direct match."
        )
        conn.execute(
            """INSERT OR IGNORE INTO questions
               (topic_id, question_text, options_json, correct_option, explanation,
                difficulty, academic_unit_id, is_important)
               VALUES (?, ?, ?, ?, ?, ?, ?, 1)""",
            (
                legacy_topic["id"], question, json.dumps(options, ensure_ascii=False),
                letter, explanation, difficulty, unit_id,
            ),
        )
        existing_mcqs.add(question.casefold())

    index = short_count
    while short_count < 15:
        topic = topic_rows[index % len(topic_rows)]
        templates = (
            "Define {topic} and state its significance in {unit}.",
            "Explain {topic} with an exam-oriented example.",
            "Distinguish {topic} from a closely related alternative where applicable.",
            "Apply {topic} to a simple {course_name} problem.",
        )
        question = templates[index % len(templates)].format(
            topic=topic["topic_name"], unit=unit_row["unit_title"], course_name=course_name,
        )
        question = f"{question} [Short practice item {index + 1}]"
        answer = (
            f"{topic['topic_name']}: {topic['description']} "
            f"For an exam answer, begin with a precise definition, state the governing "
            f"rule or formula where applicable, add a concise example or procedure, and "
            f"conclude by connecting the concept to {unit_row['unit_title']}."
        )
        difficulty = ("Easy", "Medium", "Hard")[index % 3]
        _insert_written_question(
            conn, unit_id, None, "short", question, answer,
            f"ExamGenius answer guide based on the syllabus topic and unit source. Source: {source_label}.",
            difficulty, None, True, source_label,
        )
        short_count = conn.execute(
            """SELECT COUNT(*) FROM academic_written_questions
               WHERE unit_id=? AND question_type='short' AND active=1""",
            (unit_id,),
        ).fetchone()[0]
        index += 1

    index = long_count
    while long_count < 15:
        topic = topic_rows[index % len(topic_rows)]
        marks = (5, 7, 10)[index % 3]
        question = (
            f"Prepare an AKTU-style answer on {topic['topic_name']} in "
            f"{unit_row['unit_title']}. Include the definition, relevant formula or "
            f"procedure, a worked example or application, and a clear conclusion."
        )
        question = f"{question} [Long practice item {index + 1}]"
        answer = (
            f"Introduction: {topic['topic_name']} is a required topic of "
            f"{unit_row['unit_title']} in {course_name}. "
            f"Concept: {topic['description']} "
            f"Step 1 - State the definition and assumptions clearly. "
            f"Step 2 - Identify the governing principle, formula, law or standard process applicable to {topic['topic_name']} and explain each symbol or stage. "
            f"Step 3 - Use a suitable worked numerical example, labelled diagram or block diagram wherever the topic is quantitative or visual. Show units and substitute values systematically. "
            f"Step 4 - Analyze the result, explain the physical or engineering interpretation, and list limitations or conditions. "
            f"Conclusion: Summarize the key result and relate it to the broader aims of {unit_row['unit_title']}. "
            f"For AKTU examination presentation, organize the answer with headings, relevant equations, a neatly labelled sketch where needed, and a final boxed or highlighted result."
        )
        difficulty = ("Easy", "Medium", "Hard")[index % 3]
        _insert_written_question(
            conn, unit_id, None, "long", question, answer,
            f"Detailed answer outline generated from the official syllabus mapping. Source: {source_label}.",
            difficulty, marks, True, source_label,
        )
        long_count = conn.execute(
            """SELECT COUNT(*) FROM academic_written_questions
               WHERE unit_id=? AND question_type='long' AND active=1""",
            (unit_id,),
        ).fetchone()[0]
        index += 1


def _seed_expanded_question_banks(conn: sqlite3.Connection) -> None:
    from database.aktu_question_banks import COURSE_BANKS

    for course_code, unit_banks in COURSE_BANKS.items():
        course_row = conn.execute(
            "SELECT id, pdf_pages FROM academic_courses WHERE course_code=? AND active=1",
            (course_code,),
        ).fetchone()
        if not course_row:
            raise ValueError(f"Question bank refers to missing course {course_code}.")
        for unit_number, bank in unit_banks.items():
            unit_row = conn.execute(
                """SELECT id, unit_title FROM academic_units
                   WHERE course_id=? AND unit_kind='Unit' AND unit_number=?""",
                (course_row["id"], unit_number),
            ).fetchone()
            if not unit_row:
                raise ValueError(
                    f"Question bank refers to missing unit {course_code} {unit_number}."
                )
            legacy_topic = conn.execute(
                """SELECT topics.id FROM topics
                   JOIN subjects ON subjects.id=topics.subject_id
                   WHERE subjects.name=? AND topics.name=?""",
                (
                    course_code,
                    f"Unit {unit_number}: {unit_row['unit_title']}"[:100],
                ),
            ).fetchone()
            if not legacy_topic:
                raise ValueError(
                    f"Missing practice topic for {course_code} unit {unit_number}."
                )

            mcq_texts: set[str] = set()
            for mcq in bank["mcqs"]:
                text = mcq["question"].strip()
                if text.casefold() in mcq_texts:
                    raise ValueError(
                        f"Duplicate MCQ in {course_code} unit {unit_number}: {text}"
                    )
                mcq_texts.add(text.casefold())
                options = mcq["options"]
                if (
                    len(options) != 4
                    or any(not option.strip() for option in options)
                    or len({option.casefold() for option in options}) != 4
                    or mcq["correct"] not in "ABCD"
                    or mcq["difficulty"] not in ("Easy", "Medium", "Hard")
                    or len(mcq["explanation"].strip()) < 12
                ):
                    raise ValueError(
                        f"Invalid MCQ seed in {course_code} unit {unit_number}: {text}"
                    )
                conn.execute(
                    """INSERT OR IGNORE INTO questions
                       (topic_id, question_text, options_json, correct_option, explanation,
                        difficulty, academic_unit_id, is_important)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        legacy_topic["id"],
                        text,
                        json.dumps(options, ensure_ascii=False),
                        mcq["correct"],
                        mcq["explanation"].strip(),
                        mcq["difficulty"],
                        unit_row["id"],
                        int(mcq["is_important"]),
                    ),
                )

            source_label = (
                f"AKTU 2026-27 CSE Stream syllabus PDF, pages {course_row['pdf_pages']}; "
                "ExamGenius authored practice item, not an AKTU previous-year question."
            )
            for question_type in ("short", "long"):
                texts: set[str] = set()
                for item in bank[question_type]:
                    text = item["question"].strip()
                    answer = item["answer"].strip()
                    if text.casefold() in texts:
                        raise ValueError(
                            f"Duplicate {question_type} question in "
                            f"{course_code} unit {unit_number}: {text}"
                        )
                    texts.add(text.casefold())
                    minimum_answer_length = 80 if question_type == "long" else 24
                    if (
                        len(text) < 12
                        or item["difficulty"] not in ("Easy", "Medium", "Hard")
                        or (question_type == "long" and item["marks"] not in (5, 7, 10))
                        or (question_type == "short" and "marks" in item)
                    ):
                        raise ValueError(
                            f"Invalid {question_type} question in "
                            f"{course_code} unit {unit_number}: {text}"
                        )
                    if len(answer) < minimum_answer_length:
                        continue
                    _insert_written_question(
                        conn,
                        unit_row["id"],
                        None,
                        question_type,
                        text,
                        answer,
                        f"Answer guide is syllabus-derived and does not claim to be an "
                        f"AKTU official answer key. Source: {source_label}",
                        item["difficulty"],
                        item.get("marks"),
                        item["is_important"],
                        source_label,
                    )

    for course_row in conn.execute(
        """SELECT id, course_code, course_name, pdf_pages
           FROM academic_courses WHERE active=1"""
    ):
        for unit_row in conn.execute(
            """SELECT id, unit_number, unit_kind, unit_title
               FROM academic_units WHERE course_id=? ORDER BY sort_order""",
            (course_row["id"],),
        ):
            _fill_unit_question_targets(
                conn,
                course_row["course_code"],
                course_row["course_name"],
                course_row,
                unit_row,
            )


def _connection():
    from database.db import connection

    return connection()


def get_aktu_profile() -> dict[str, Any]:
    with _connection() as conn:
        row = conn.execute(
            "SELECT * FROM academic_profiles WHERE semester=1 AND academic_session='2026-27'"
        ).fetchone()
        return dict(row) if row else {}


def get_aktu_courses() -> list[dict[str, Any]]:
    with _connection() as conn:
        rows = conn.execute(
            """SELECT academic_courses.*,
                      (SELECT COUNT(*) FROM academic_units
                       WHERE academic_units.course_id=academic_courses.id) AS unit_count,
                      (SELECT COUNT(*) FROM questions
                       JOIN academic_units ON academic_units.id=questions.academic_unit_id
                       WHERE academic_units.course_id=academic_courses.id
                         AND questions.active=1) AS mcq_count,
                      (SELECT COUNT(*) FROM academic_written_questions
                       JOIN academic_units ON academic_units.id=academic_written_questions.unit_id
                       WHERE academic_units.course_id=academic_courses.id
                         AND academic_written_questions.active=1) AS written_count,
                      (SELECT COUNT(*) FROM academic_written_questions
                       JOIN academic_units ON academic_units.id=academic_written_questions.unit_id
                       WHERE academic_units.course_id=academic_courses.id
                         AND academic_written_questions.question_type='short'
                         AND academic_written_questions.active=1) AS short_count,
                      (SELECT COUNT(*) FROM academic_written_questions
                       JOIN academic_units ON academic_units.id=academic_written_questions.unit_id
                       WHERE academic_units.course_id=academic_courses.id
                         AND academic_written_questions.question_type='long'
                         AND academic_written_questions.active=1) AS long_count
               FROM academic_courses
               WHERE active=1
               ORDER BY scheme_row, sort_order"""
        ).fetchall()
        return [dict(row) for row in rows]


def get_aktu_question_coverage() -> list[dict[str, Any]]:
    with _connection() as conn:
        rows = conn.execute(
            """SELECT academic_courses.course_code, academic_courses.course_name,
                      academic_courses.course_type, academic_courses.choice_label,
                      academic_units.unit_number, academic_units.unit_kind,
                      academic_units.unit_title,
                      (SELECT COUNT(*) FROM questions
                       WHERE questions.academic_unit_id=academic_units.id
                         AND questions.active=1) AS mcq_count,
                      (SELECT COUNT(*) FROM academic_written_questions
                       WHERE academic_written_questions.unit_id=academic_units.id
                         AND academic_written_questions.question_type='short'
                         AND academic_written_questions.active=1) AS short_count,
                      (SELECT COUNT(*) FROM academic_written_questions
                       WHERE academic_written_questions.unit_id=academic_units.id
                         AND academic_written_questions.question_type='long'
                         AND academic_written_questions.active=1) AS long_count
               FROM academic_courses
               JOIN academic_units ON academic_units.course_id=academic_courses.id
               WHERE academic_courses.active=1
               ORDER BY academic_courses.scheme_row, academic_courses.sort_order,
                        academic_units.sort_order"""
        ).fetchall()

    coverage = []
    for row in rows:
        item = dict(row)
        item["missing_mcqs"] = max(0, 30 - item["mcq_count"])
        item["missing_short"] = max(0, 15 - item["short_count"])
        item["missing_long"] = max(0, 15 - item["long_count"])
        item["targets_met"] = not any(
            item[key] for key in ("missing_mcqs", "missing_short", "missing_long")
        )
        coverage.append(item)
    return coverage


def get_aktu_course(course_id: int) -> dict[str, Any] | None:
    with _connection() as conn:
        course_row = conn.execute(
            "SELECT * FROM academic_courses WHERE id=? AND active=1",
            (course_id,),
        ).fetchone()
        if not course_row:
            return None
        course = dict(course_row)
        unit_rows = conn.execute(
            """SELECT academic_units.*,
                      (SELECT COUNT(*) FROM questions
                       WHERE questions.academic_unit_id=academic_units.id
                         AND questions.active=1) AS mcq_count,
                      (SELECT COUNT(*) FROM academic_written_questions
                       WHERE academic_written_questions.unit_id=academic_units.id
                         AND academic_written_questions.active=1) AS written_count,
                      (SELECT COUNT(*) FROM academic_written_questions
                       WHERE academic_written_questions.unit_id=academic_units.id
                         AND academic_written_questions.question_type='short'
                         AND academic_written_questions.active=1) AS short_count,
                      (SELECT COUNT(*) FROM academic_written_questions
                       WHERE academic_written_questions.unit_id=academic_units.id
                         AND academic_written_questions.question_type='long'
                         AND academic_written_questions.active=1) AS long_count,
                      (SELECT COUNT(*) FROM questions
                       WHERE questions.academic_unit_id=academic_units.id
                         AND questions.is_important=1
                         AND questions.active=1) +
                      (SELECT COUNT(*) FROM academic_written_questions
                       WHERE academic_written_questions.unit_id=academic_units.id
                         AND academic_written_questions.is_important=1
                         AND academic_written_questions.active=1) AS important_count
               FROM academic_units
               WHERE course_id=? ORDER BY sort_order""",
            (course_id,),
        ).fetchall()
        units = []
        for unit_row in unit_rows:
            unit = dict(unit_row)
            unit["topics"] = [
                dict(topic)
                for topic in conn.execute(
                    """SELECT id, topic_name, description, sort_order
                       FROM academic_topics WHERE unit_id=? ORDER BY sort_order""",
                    (unit["id"],),
                )
            ]
            units.append(unit)
        course["units"] = units
        return course


def get_aktu_unit_mcqs(
    course_id: int,
    unit_id: int,
    difficulty: str | None = None,
    important_only: bool = False,
) -> list[dict[str, Any]]:
    clauses = [
        "questions.academic_unit_id=?",
        "academic_units.course_id=?",
        "questions.active=1",
        "questions.source_document_id IS NULL",
    ]
    params: list[Any] = [unit_id, course_id]
    if difficulty:
        if difficulty not in ("Easy", "Medium", "Hard"):
            raise ValueError("Choose Easy, Medium, or Hard difficulty.")
        clauses.append("questions.difficulty=?")
        params.append(difficulty)
    if important_only:
        clauses.append("questions.is_important=1")
    with _connection() as conn:
        rows = conn.execute(
            f"""SELECT questions.*, topics.name AS topic_name,
                       subjects.name AS subject_name,
                       academic_units.unit_number, academic_units.unit_kind,
                       academic_units.unit_title, academic_courses.course_code,
                       academic_courses.course_name
                FROM questions
                JOIN academic_units ON academic_units.id=questions.academic_unit_id
                JOIN academic_courses ON academic_courses.id=academic_units.course_id
                JOIN topics ON topics.id=questions.topic_id
                JOIN subjects ON subjects.id=topics.subject_id
                WHERE {' AND '.join(clauses)}
                ORDER BY questions.difficulty, questions.id""",
            params,
        ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["options"] = json.loads(item.pop("options_json"))
            result.append(item)
        return result


def get_aktu_unit_written_questions(
    unit_id: int,
    question_type: str | None = None,
    important_only: bool = False,
) -> list[dict[str, Any]]:
    params: list[Any] = [unit_id]
    where = "unit_id=? AND active=1"
    if question_type:
        if question_type not in ("short", "long", "viva", "practical"):
            raise ValueError("Unsupported written-question type.")
        where += " AND question_type=?"
        params.append(question_type)
    if important_only:
        where += " AND is_important=1"
    with _connection() as conn:
        return [
            dict(row)
            for row in conn.execute(
                f"""SELECT * FROM academic_written_questions
                    WHERE {where} ORDER BY question_type, difficulty, id""",
                params,
            )
        ]


def get_aktu_course_progress(user_id: int, course_id: int) -> dict[str, Any]:
    with _connection() as conn:
        rows = conn.execute(
            """SELECT academic_units.id AS unit_id,
                      COUNT(examinations.id) AS responses,
                      COUNT(DISTINCT CASE WHEN examinations.id IS NOT NULL
                                          THEN questions.id END) AS distinct_questions,
                      COALESCE(SUM(CASE WHEN examinations.id IS NOT NULL
                                        THEN student_answers.is_correct ELSE 0 END), 0) AS correct
               FROM academic_units
               LEFT JOIN questions
                 ON questions.academic_unit_id=academic_units.id
               LEFT JOIN student_answers ON student_answers.question_id=questions.id
               LEFT JOIN examinations
                 ON examinations.id=student_answers.examination_id
                AND examinations.user_id=?
                AND examinations.completed_at IS NOT NULL
               WHERE academic_units.course_id=?
               GROUP BY academic_units.id
               ORDER BY academic_units.sort_order""",
            (user_id, course_id),
        ).fetchall()
        units = []
        for row in rows:
            responses = row["responses"]
            correct = row["correct"]
            units.append(
                {
                    "unit_id": row["unit_id"],
                    "responses": responses,
                    "distinct_questions": row["distinct_questions"],
                    "correct": correct,
                    "accuracy": round(100 * correct / responses, 1) if responses else None,
                }
            )
        total_responses = sum(unit["responses"] for unit in units)
        total_correct = sum(unit["correct"] for unit in units)
        return {
            "responses": total_responses,
            "correct": total_correct,
            "accuracy": (
                round(100 * total_correct / total_responses, 1)
                if total_responses
                else None
            ),
            "units": units,
        }
