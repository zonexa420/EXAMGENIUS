from html import escape
import random
import time

import streamlit as st
from streamlit_autorefresh import st_autorefresh

from core.analytics import build_topic_performance
from database.db import (
    create_exam,
    get_questions,
    get_subjects,
    get_topics,
    submit_exam,
)
from database.aktu_db import get_aktu_unit_mcqs


def _start_exam_from_pool(
    user_id,
    title,
    pool,
    count,
    duration,
    negative_marking,
):
    if len(pool) < count:
        return False, f"Only {len(pool)} matching questions are available; choose fewer questions or broaden the filters."

    performance = build_topic_performance(user_id)
    accuracy_by_topic = {row["topic"]: row["accuracy"] for row in performance}
    pool.sort(key=lambda q: (accuracy_by_topic.get(q["topic_name"], 100), random.random()))
    selected = pool[: min(len(pool), count * 2)]
    random.shuffle(selected)
    selected = selected[:count]
    duration_seconds = duration * 60
    exam_id = create_exam(user_id, title, duration_seconds, negative_marking, count)
    st.session_state.active_exam = {
        "id": exam_id,
        "questions": selected,
        "deadline": time.time() + duration_seconds,
        "duration_seconds": duration_seconds,
        "title": title,
        "negative_marking": negative_marking,
    }
    return True, ""


def _start_exam(user_id, subject, topic, difficulty, count, duration, negative_marking):
    subject_id = subject["id"] if subject["id"] != 0 else None
    topic_id = topic["id"] if topic["id"] != 0 else None
    pool = get_questions(subject_id, topic_id, difficulty)
    title = f'{subject["name"]} · {difficulty} practice'
    return _start_exam_from_pool(
        user_id, title, pool, count, duration, negative_marking
    )


def start_aktu_exam(
    user_id,
    course_id,
    unit_id,
    title,
    difficulty,
    count,
    duration,
    negative_marking=0.0,
):
    pool = get_aktu_unit_mcqs(course_id, unit_id, difficulty)
    return _start_exam_from_pool(
        user_id, title, pool, count, duration, negative_marking
    )


def _finish_exam(user_id, exam):
    _save_current_exam_answer(exam["id"])
    stored_answers = dict(
        st.session_state.get(f'exam_answers_{exam["id"]}', {})
    )
    for question in exam["questions"]:
        widget_key = f'answer_{exam["id"]}_{question["id"]}'
        if widget_key in st.session_state:
            stored_answers[str(question["id"])] = _normalize_answer(
                st.session_state[widget_key]
            )
    answers = {
        str(question["id"]): stored_answers.get(str(question["id"]))
        for question in exam["questions"]
    }
    result = submit_exam(user_id, exam["id"], exam["questions"], answers)
    st.session_state.last_result = result
    st.session_state.pop("active_exam", None)
    st.session_state.pop(f'exam_answers_{exam["id"]}', None)
    st.session_state.pop(f'exam_nav_{exam["id"]}', None)
    st.session_state.pop(f'exam_jump_{exam["id"]}', None)
    st.session_state.navigation = "Practice exam"
    st.session_state.navigation_radio = "Practice exam"
    st.rerun()


def _normalize_answer(value):
    if not value or value.startswith("—"):
        return None
    for letter in "ABCD":
        if value.startswith(f"{letter}. "):
            return letter
    return None


def _save_exam_answer(exam_id, question_id):
    widget_key = f"answer_{exam_id}_{question_id}"
    answers_key = f"exam_answers_{exam_id}"
    answers = dict(st.session_state.get(answers_key, {}))
    answers[str(question_id)] = _normalize_answer(
        st.session_state.get(widget_key)
    )
    st.session_state[answers_key] = answers


def _sync_exam_navigation(exam_id):
    _save_current_exam_answer(exam_id)
    nav_key = f"exam_nav_{exam_id}"
    jump_key = f"exam_jump_{exam_id}"
    question_index = st.session_state.get(
        jump_key, st.session_state.get(nav_key, 0)
    )
    st.session_state[nav_key] = question_index
    st.session_state[jump_key] = question_index


def _set_exam_navigation(exam_id, question_index):
    _save_current_exam_answer(exam_id)
    st.session_state[f"exam_nav_{exam_id}"] = question_index
    st.session_state[f"exam_jump_{exam_id}"] = question_index


def _save_current_exam_answer(exam_id):
    exam = st.session_state.get("active_exam")
    if not exam or exam["id"] != exam_id:
        return
    question_index = st.session_state.get(f"exam_nav_{exam_id}", 0)
    question = exam["questions"][question_index]
    widget_key = f'answer_{exam_id}_{question["id"]}'
    if widget_key not in st.session_state:
        return
    answers_key = f"exam_answers_{exam_id}"
    answers = dict(st.session_state.get(answers_key, {}))
    answers[str(question["id"])] = _normalize_answer(
        st.session_state[widget_key]
    )
    st.session_state[answers_key] = answers


def _count_answered_questions(questions, saved_answers, visible_answers):
    return sum(
        (
            saved_answers.get(str(question["id"]))
            or _normalize_answer(visible_answers.get(str(question["id"])))
        )
        is not None
        for question in questions
    )


def render_quiz(user):
    exam = st.session_state.get("active_exam")
    if exam:
        remaining = max(0, int(exam["deadline"] - time.time()))
        if remaining <= 0:
            st.warning("Time is up. Your exam is being submitted.")
            _finish_exam(user["id"], exam)
            return
        st_autorefresh(interval=1000, key=f'timer_{exam["id"]}')
        timer_class = "exam-timer timer-urgent" if remaining <= 30 else "exam-timer"
        saved_answers = st.session_state.get(f'exam_answers_{exam["id"]}', {})
        visible_answers = {
            str(question["id"]): st.session_state.get(
                f'answer_{exam["id"]}_{question["id"]}'
            )
            for question in exam["questions"]
        }
        answered_count = _count_answered_questions(
            exam["questions"], saved_answers, visible_answers
        )
        st.markdown(
            f"""
            <div class="exam-heading">
              <div>
                <div class="eyebrow">FOCUSED EXAM SESSION</div>
                <h1>{escape(exam["title"])}</h1>
              </div>
              <div class="{timer_class}">
                <span>TIME REMAINING</span>
                <strong>{remaining // 60:02d}:{remaining % 60:02d}</strong>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption(
            f'Negative marking: {exam["negative_marking"]} points per incorrect answer '
            "· Your responses are saved when you submit."
        )
        st.progress(remaining / exam["duration_seconds"])
        st.markdown(
            f'<div class="exam-progress-copy">{answered_count} of '
            f'{len(exam["questions"])} questions answered</div>',
            unsafe_allow_html=True,
        )
        exam_id = exam["id"]
        nav_key = f"exam_nav_{exam_id}"
        jump_key = f"exam_jump_{exam_id}"
        st.session_state.setdefault(nav_key, 0)
        st.session_state[nav_key] = min(
            max(0, st.session_state[nav_key]), len(exam["questions"]) - 1
        )
        st.session_state.setdefault(jump_key, st.session_state[nav_key])
        st.selectbox(
            "Question navigation",
            range(len(exam["questions"])),
            format_func=lambda index: f"Question {index + 1} of {len(exam['questions'])}",
            key=jump_key,
            on_change=_sync_exam_navigation,
            args=(exam_id,),
        )
        index = st.session_state[nav_key]
        question = exam["questions"][index]
        with st.container(border=True, key=f'exam_question_{question["id"]}'):
            st.markdown(
                f'<div class="exam-question-label">QUESTION {index + 1:02d} '
                f'OF {len(exam["questions"]):02d}</div>',
                unsafe_allow_html=True,
            )
            st.markdown(
                f'<div class="exam-question-text">{escape(question["question_text"])}</div>',
                unsafe_allow_html=True,
            )
            options = ["— Select an answer —"] + [
                f"{letter}. {text}" for letter, text in zip("ABCD", question["options"])
            ]
            answer_widget_key = f'answer_{exam_id}_{question["id"]}'
            saved_answer = saved_answers.get(str(question["id"]))
            if (
                saved_answer in ("A", "B", "C", "D")
                and _normalize_answer(st.session_state.get(answer_widget_key)) is None
            ):
                option_text = question["options"]["ABCD".index(saved_answer)]
                st.session_state[answer_widget_key] = f"{saved_answer}. {option_text}"
            st.radio(
                f"Answer {index + 1}",
                options,
                key=answer_widget_key,
                label_visibility="collapsed",
                on_change=_save_exam_answer,
                args=(exam_id, question["id"]),
            )
        previous_col, position_col, next_col = st.columns([1, 2, 1])
        previous_col.button(
            "Previous",
            disabled=index == 0,
            key=f"exam_previous_{exam_id}",
            on_click=_set_exam_navigation,
            args=(exam_id, max(0, index - 1)),
            use_container_width=True,
        )
        position_col.caption(
            f"Question {index + 1} of {len(exam['questions'])}"
        )
        next_col.button(
            "Next",
            disabled=index == len(exam["questions"]) - 1,
            key=f"exam_next_{exam_id}",
            on_click=_set_exam_navigation,
            args=(exam_id, min(len(exam["questions"]) - 1, index + 1)),
            use_container_width=True,
        )
        if st.button("Submit exam", type="primary", use_container_width=True):
            _finish_exam(user["id"], exam)
        return

    st.title("AI Quiz Generator")
    if "last_result" in st.session_state:
        result = st.session_state.pop("last_result")
        correct_count = sum(
            answer["selected"] == answer["correct"] for answer in result["answers"]
        )
        if result["percentage"] >= 80:
            result_message = "Excellent work — your preparation is paying off."
        elif result["percentage"] >= 50:
            result_message = "Good progress — keep building your momentum."
        else:
            result_message = "Every attempt is progress. Review, practice, and try again."
        st.markdown(
            f"""
            <section class="result-hero">
              <div class="eyebrow">EXAM COMPLETE · {len(result["answers"])} QUESTIONS</div>
              <h1>{result["percentage"]:.1f}% — {result_message}</h1>
              <p>Final score: {result["score"]:.2f} / {result["max_score"]:.0f} points</p>
            </section>
            """,
            unsafe_allow_html=True,
        )
        score_col, correct_col, questions_col = st.columns(3)
        score_col.metric("FINAL SCORE", f'{result["percentage"]:.1f}%')
        correct_col.metric("CORRECT ANSWERS", f'{correct_count} / {len(result["answers"])}')
        questions_col.metric("QUESTIONS", len(result["answers"]))
        st.subheader("Answer review")
        for index, answer in enumerate(result["answers"], start=1):
            is_correct = answer["selected"] == answer["correct"]
            status_class = "review-correct" if is_correct else "review-incorrect"
            status_label = "Correct" if is_correct else "Review this answer"
            with st.container(border=True, key=f'review_answer_{index}'):
                st.markdown(
                    f'<div class="{status_class}">{"✓" if is_correct else "↗"} '
                    f'{index:02d} · {status_label}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f'**{answer["question"]}**'
                )
                st.caption(
                    f'Your answer: {answer["selected"] or "Not answered"} · '
                    f'Correct answer: {answer["correct"]}'
                )
                st.write(answer["explanation"])
        st.divider()

    subjects = [{"id": 0, "name": "All subjects"}] + get_subjects()
    subject = st.selectbox("Subject", subjects, format_func=lambda item: item["name"])
    subject_id = subject["id"] or None
    topics = [{"id": 0, "name": "All topics"}] + get_topics(subject_id)
    topic = st.selectbox("Topic", topics, format_func=lambda item: item["name"])
    col1, col2 = st.columns(2)
    difficulty = col1.selectbox("Difficulty", ["Easy", "Medium", "Hard"])
    topic_id = topic["id"] or None
    available_questions = len(
        get_questions(subject_id, topic_id, difficulty)
    )
    if available_questions == 0:
        st.warning(
            "There are no active questions for this subject, topic, and difficulty yet. "
            "Choose different filters or ask an admin to add questions."
        )
        return
    question_limit = min(20, available_questions)
    count = col2.number_input(
        "Number of questions",
        min_value=1,
        max_value=question_limit,
        value=min(5, question_limit),
        help=f"{available_questions} question(s) currently match these filters.",
    )
    st.caption(f"{available_questions} question(s) available for this selection.")
    col3, col4 = st.columns(2)
    duration = col3.number_input("Time limit (minutes)", min_value=1, max_value=120, value=10)
    negative = col4.number_input(
        "Negative marking per incorrect answer",
        min_value=0.0,
        max_value=1.0,
        value=0.0,
        step=0.25,
    )
    st.caption(
        "Questions come from the local question bank. If you have performance history, "
        "lower-accuracy topics are prioritized within the selected filters."
    )
    if st.button("Generate and start exam", type="primary", use_container_width=True):
        started, message = _start_exam(
            user["id"], subject, topic, difficulty, int(count), int(duration), float(negative)
        )
        if started:
            st.rerun()
        st.error(message)
