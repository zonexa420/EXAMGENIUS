"""Student-facing AKTU Semester I catalog and question-bank pages."""

from collections import defaultdict
from html import escape

import streamlit as st

from core.quiz import start_aktu_exam
from database.aktu_db import (
    get_aktu_course,
    get_aktu_course_progress,
    get_aktu_courses,
    get_aktu_profile,
    get_aktu_unit_mcqs,
    get_aktu_unit_written_questions,
)


def _open_course(course_id: int) -> None:
    st.session_state.aktu_course_id = course_id
    st.session_state.navigation = "AKTU Semester I"
    st.session_state.navigation_radio = "AKTU Semester I"


def _show_course_cards(courses: list[dict], prefix: str) -> None:
    groups: dict[str, list[dict]] = defaultdict(list)
    for course in courses:
        groups[course["choice_group"]].append(course)

    for group_courses in groups.values():
        st.markdown(f"#### {escape(group_courses[0]['choice_label'])}")
        columns = st.columns(3)
        for index, course in enumerate(group_courses):
            with columns[index % len(columns)]:
                with st.container(border=True):
                    st.markdown(
                        f'<div class="aktu-course-code">{escape(course["course_code"])}</div>'
                        f'<div class="aktu-course-title">{escape(course["course_name"])}</div>',
                        unsafe_allow_html=True,
                    )
                    credits = (
                        f'{course["credits"]} credit(s)'
                        if course["credits"] not in (None, 0)
                        else "Non-credit"
                    )
                    st.caption(
                        f'{escape(course["course_category"])} · {credits} · '
                        f'{course["unit_count"]} unit(s)'
                    )
                    st.caption(
                        f'{course["mcq_count"]} MCQ(s) · '
                        f'{course["short_count"]} short · {course["long_count"]} long answer(s)'
                    )
                    st.button(
                        "Open subject",
                        key=f"{prefix}_{course['id']}",
                        on_click=_open_course,
                        args=(course["id"],),
                        use_container_width=True,
                    )


def render_aktu_dashboard() -> None:
    profile = get_aktu_profile()
    courses = get_aktu_courses()
    if not profile or not courses:
        st.error("The Semester I catalog is unavailable. Check the database initialization.")
        return

    st.markdown(
        """
        <section class="aktu-hero">
          <div class="eyebrow">AKTU · 2026–27 · CSE (AI &amp; ML)</div>
          <h2>Semester I course catalog</h2>
          <p>Official course options, unit-wise syllabus and locally stored practice material.</p>
        </section>
        """,
        unsafe_allow_html=True,
    )
    st.caption(
        "Alternative courses are shown separately in their official choice groups. "
        "Do not add credits for every alternative together. The catalog is for Semester I only."
    )
    _show_course_cards(courses, "aktu_dashboard_open")


def _render_course_catalog() -> None:
    courses = get_aktu_courses()
    if not courses:
        st.error("No Semester I courses were found in the database.")
        return
    search = st.text_input(
        "Find a subject",
        placeholder="Search by course code or subject name",
        key="aktu_course_search",
    ).strip().casefold()
    if search:
        courses = [
            course
            for course in courses
            if search in course["course_code"].casefold()
            or search in course["course_name"].casefold()
        ]
    if not courses:
        st.info("No Semester I courses match that search.")
        return
    _show_course_cards(courses, "aktu_catalog_open")


def _render_mcq_practice(user: dict, course: dict, unit: dict) -> None:
    questions = get_aktu_unit_mcqs(course["id"], unit["id"])
    if not questions:
        st.info("This syllabus unit has no MCQs in the local question bank yet.")
        return

    st.caption(f'{len(questions)} MCQ(s) are available for this unit.')
    difficulty_options = ["All difficulties", "Easy", "Medium", "Hard"]
    selected_difficulty = st.selectbox(
        "Practice difficulty",
        difficulty_options,
        key=f"aktu_diff_{course['id']}_{unit['id']}",
    )
    visible_questions = (
        questions
        if selected_difficulty == "All difficulties"
        else [
            question
            for question in questions
            if question["difficulty"] == selected_difficulty
        ]
    )
    if not visible_questions:
        st.info("There are no questions at this difficulty for the selected unit.")
        return

    answer_key_prefix = f"aktu_bank_answer_{user['id']}_{unit['id']}"
    result_key = f"aktu_bank_result_{user['id']}_{unit['id']}"
    with st.form(f"aktu_mcq_form_{user['id']}_{unit['id']}"):
        for question_number, question in enumerate(visible_questions, start=1):
            with st.container(border=True):
                st.markdown(f"**{question_number}. {question['question_text']}**")
                st.caption(question["difficulty"])
                st.radio(
                    f"Answer question {question_number}",
                    ["— Select an answer —"]
                    + [
                        f"{letter}. {text}"
                        for letter, text in zip("ABCD", question["options"])
                    ],
                    key=f"{answer_key_prefix}_{question['id']}",
                    label_visibility="collapsed",
                )
        submitted = st.form_submit_button(
            "Check answers and calculate score",
            type="primary",
            use_container_width=True,
        )

    question_ids = tuple(question["id"] for question in visible_questions)
    if submitted:
        selected_answers = {
            question["id"]: st.session_state.get(
                f"{answer_key_prefix}_{question['id']}", "— Select an answer —"
            )
            for question in visible_questions
        }
        correct_count = sum(
            selected_answers[question["id"]].startswith(
                f'{question["correct_option"]}. '
            )
            for question in visible_questions
        )
        st.session_state[result_key] = {
            "question_ids": question_ids,
            "selected_answers": selected_answers,
            "correct_count": correct_count,
        }

    result = st.session_state.get(result_key)
    if result and result["question_ids"] == question_ids:
        attempted = sum(
            not result["selected_answers"][question["id"]].startswith("—")
            for question in visible_questions
        )
        score_col, attempted_col, accuracy_col = st.columns(3)
        score_col.metric("CORRECT", f'{result["correct_count"]} / {len(visible_questions)}')
        attempted_col.metric("ANSWERED", f"{attempted} / {len(visible_questions)}")
        accuracy_col.metric(
            "ACCURACY",
            f'{100 * result["correct_count"] / len(visible_questions):.1f}%',
        )
        st.markdown("#### Answer review")
        for index, question in enumerate(visible_questions, start=1):
            selected = result["selected_answers"][question["id"]]
            is_correct = selected.startswith(f'{question["correct_option"]}. ')
            correct_text = question["options"]["ABCD".index(question["correct_option"])]
            with st.container(border=True):
                st.markdown(
                    f'{"✅" if is_correct else "❌"} **{index}. '
                    f'{question["question_text"]}**'
                )
                st.caption(
                    f'Your answer: {selected if not selected.startswith("—") else "Not answered"} · '
                    f"Correct: {question['correct_option']}. {correct_text}"
                )
                st.write(question["explanation"])


def _render_unit_test(user: dict, course: dict, unit: dict) -> None:
    st.markdown("#### Timed unit practice")
    difficulty = st.selectbox(
        "Exam difficulty",
        ["Easy", "Medium", "Hard"],
        key=f"aktu_exam_diff_{course['id']}_{unit['id']}",
    )
    exam_pool = get_aktu_unit_mcqs(course["id"], unit["id"], difficulty)
    if not exam_pool:
        st.info(f"No {difficulty.lower()} MCQs are available for a timed exam in this unit.")
        return
    count_col, time_col, marking_col = st.columns(3)
    count = int(
        count_col.number_input(
            "Question count",
            min_value=1,
            max_value=min(20, len(exam_pool)),
            value=min(5, len(exam_pool)),
            key=f"aktu_exam_count_{course['id']}_{unit['id']}_{difficulty}",
        )
    )
    duration = int(
        time_col.number_input(
            "Minutes",
            min_value=1,
            max_value=120,
            value=max(1, count * 2),
            key=f"aktu_exam_time_{course['id']}_{unit['id']}",
        )
    )
    negative = float(
        marking_col.number_input(
            "Negative marking",
            min_value=0.0,
            max_value=1.0,
            value=0.0,
            step=0.25,
            key=f"aktu_exam_negative_{course['id']}_{unit['id']}",
        )
    )
    st.caption(f"{len(exam_pool)} matching question(s) available.")
    if st.button(
        "Start timed unit exam",
        type="primary",
        key=f"aktu_exam_start_{course['id']}_{unit['id']}",
        use_container_width=True,
    ):
        title = (
            f'{course["course_code"]} · {unit["unit_kind"]} {unit["unit_number"]} '
            f'· {difficulty} practice'
        )
        started, message = start_aktu_exam(
            user["id"],
            course["id"],
            unit["id"],
            title,
            difficulty,
            count,
            duration,
            negative,
        )
        if started:
            st.rerun()
        st.error(message)


def _render_written_bank(unit: dict, question_type: str | None = None) -> None:
    questions = get_aktu_unit_written_questions(unit["id"], question_type)
    if not questions:
        label = f"{question_type} " if question_type else ""
        st.info(f"No {label}questions are available for this unit yet.")
        return
    for index, question in enumerate(questions, start=1):
        marks_label = f' · {question["marks"]} marks' if question["marks"] else ""
        with st.expander(
            f'{index}. {question["difficulty"]}{marks_label} — '
            f'{question["question_text"]}',
            expanded=False,
        ):
            st.markdown("**Study answer**")
            st.write(question["answer_text"])
            st.markdown("**Answer note**")
            st.write(question["explanation"])
            st.caption(question["source_label"])


def _render_important_questions(course: dict, unit: dict) -> None:
    mcqs = get_aktu_unit_mcqs(course["id"], unit["id"], important_only=True)
    written = get_aktu_unit_written_questions(unit["id"], important_only=True)
    if not mcqs and not written:
        st.info("No questions are currently tagged as syllabus-focused for this unit.")
        return
    st.caption(
        "These are selected for syllabus coverage and revision. They are not represented "
        "as verified AKTU previous-year or frequently asked questions."
    )
    if mcqs:
        st.markdown("#### Important MCQs")
        for index, question in enumerate(mcqs, start=1):
            correct_text = question["options"]["ABCD".index(question["correct_option"])]
            with st.expander(f'{index}. {question["question_text"]}'):
                for letter, option in zip("ABCD", question["options"]):
                    st.write(f"{letter}. {option}")
                st.success(f'Correct answer: {question["correct_option"]}. {correct_text}')
                st.write(question["explanation"])
    if written:
        st.markdown("#### Important written questions")
        for index, question in enumerate(written, start=1):
            marks_label = f' · {question["marks"]} marks' if question["marks"] else ""
            with st.expander(
                f'{index}. {question["question_type"].title()}{marks_label} — '
                f'{question["question_text"]}'
            ):
                st.write(question["answer_text"])
                st.write(question["explanation"])


def _render_exam_section(user: dict, course: dict, unit: dict) -> None:
    _render_unit_test(user, course, unit)
    st.caption("Completed timed tests are saved through the existing examination history.")


def _render_course_detail(user: dict, course_id: int) -> None:
    course = get_aktu_course(course_id)
    if not course:
        st.error("This course is no longer available in the Semester I catalog.")
        st.session_state.pop("aktu_course_id", None)
        return
    if st.button("← All Semester I subjects", key="aktu_back_to_catalog"):
        st.session_state.pop("aktu_course_id", None)
        st.rerun()

    st.markdown(
        f"""
        <div class="page-heading">
          <div class="eyebrow">{escape(course["course_code"])} · {escape(course["course_category"])}</div>
          <h1>{escape(course["course_name"])}</h1>
          <p>{escape(course["choice_label"])}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    credits = (
        f'{course["credits"]} credit(s)'
        if course["credits"] not in (None, 0)
        else "Non-credit"
    )
    meta1, meta2, meta3, meta4 = st.columns(4)
    meta1.metric("COURSE CODE", course["course_code"])
    meta2.metric("CATEGORY", course["course_category"])
    meta3.metric("CREDITS", credits)
    meta4.metric("UNITS / MODULES", len(course["units"]))
    st.caption(
        f'Official source: [{course["source_url"]}]({course["source_url"]}) · '
        f'PDF pages {course["pdf_pages"]}'
    )
    if course["syllabus_note"]:
        st.info(course["syllabus_note"])

    if not course["units"]:
        st.warning(
            "The linked official syllabus lists this course in the structure table but "
            "does not provide unit-wise topics. No topics or questions have been invented."
        )
        return

    progress = get_aktu_course_progress(user["id"], course_id)
    progress_col, accuracy_col, responses_col = st.columns(3)
    progress_col.metric("SAVED RESPONSES", progress["responses"])
    accuracy_col.metric(
        "MCQ ACCURACY",
        f'{progress["accuracy"]:.1f}%' if progress["accuracy"] is not None else "—",
    )
    responses_col.metric(
        "QUESTIONS ATTEMPTED",
        sum(unit["distinct_questions"] for unit in progress["units"]),
    )

    units = course["units"]
    selected_unit = st.selectbox(
        "Choose a unit or module",
        units,
        format_func=lambda item: (
            f'{item["unit_kind"]} {item["unit_number"]} · {item["unit_title"]} '
            f'({item["mcq_count"]} MCQs · {item["short_count"]} short · '
            f'{item["long_count"]} long)'
        ),
        key=f"aktu_unit_{course_id}",
    )
    current_progress = next(
        row for row in progress["units"] if row["unit_id"] == selected_unit["id"]
    )
    if current_progress["responses"]:
        st.progress(current_progress["accuracy"] / 100)
        st.caption(
            f'{current_progress["correct"]} correct of {current_progress["responses"]} '
            f'saved response(s) · {current_progress["accuracy"]:.1f}% accuracy'
        )
    else:
        st.caption("No completed exam responses have been saved for this unit yet.")

    coverage = st.columns(3)
    coverage[0].metric("MCQs", selected_unit["mcq_count"], "minimum 30 per unit")
    coverage[1].metric("Short answers", selected_unit["short_count"], "minimum 15 per unit")
    coverage[2].metric("Long answers", selected_unit["long_count"], "minimum 10 per unit")
    if (
        selected_unit["mcq_count"] < 30
        or selected_unit["short_count"] < 15
        or selected_unit["long_count"] < 10
    ):
        st.info("The question-bank expansion for this unit is still in progress.")
    else:
        st.success("The current question counts meet the requested per-unit minimums.")

    tab_labels = [
        "Syllabus",
        "MCQ Practice",
        "Short answers",
        "Long answers",
        "Important",
        "Unit test",
    ]
    if course["course_type"].startswith("Lab"):
        tab_labels.append("Lab viva / practical")
    tab_labels.append("Progress")
    tabs = iter(st.tabs(tab_labels))
    syllabus_tab, mcq_tab, short_tab, long_tab, important_tab, test_tab = (
        next(tabs) for _ in range(6)
    )
    lab_tab = next(tabs) if course["course_type"].startswith("Lab") else None
    progress_tab = next(tabs)
    with syllabus_tab:
        st.markdown(f"### {selected_unit['unit_title']}")
        if selected_unit["weightage_percent"] is not None:
            st.caption(f'Official unit weightage: {selected_unit["weightage_percent"]}%')
        if selected_unit["hours"] is not None:
            st.caption(f'Official listed hours: {selected_unit["hours"]}')
        for topic in selected_unit["topics"]:
            st.markdown(f"**{topic['topic_name']}**")
            if topic["description"] != topic["topic_name"]:
                st.write(topic["description"])
        if not selected_unit["topics"]:
            st.info("The official PDF lists this unit without a separately named topic.")
    with mcq_tab:
        _render_mcq_practice(user, course, selected_unit)
    with short_tab:
        _render_written_bank(selected_unit, "short")
    with long_tab:
        _render_written_bank(selected_unit, "long")
    with important_tab:
        _render_important_questions(course, selected_unit)
    with test_tab:
        _render_exam_section(user, course, selected_unit)
    if lab_tab:
        with lab_tab:
            _render_written_bank(selected_unit)
    with progress_tab:
        if not progress["responses"]:
            st.info("Complete a saved AKTU unit exam to see progress here.")
        else:
            st.dataframe(
                [
                    {
                        "Unit": next(
                            unit["unit_title"]
                            for unit in units
                            if unit["id"] == item["unit_id"]
                        ),
                        "Questions attempted": item["distinct_questions"],
                        "Saved responses": item["responses"],
                        "Correct": item["correct"],
                        "Accuracy": (
                            f'{item["accuracy"]:.1f}%'
                            if item["accuracy"] is not None
                            else "—"
                        ),
                    }
                    for item in progress["units"]
                ],
                use_container_width=True,
                hide_index=True,
            )


def render_aktu_page(user: dict) -> None:
    profile = get_aktu_profile()
    st.markdown(
        f"""
        <div class="page-heading">
          <div class="eyebrow">{escape(profile.get("university", "AKTU"))} · 2026–27</div>
          <h1>Semester I · CSE (AI &amp; ML)</h1>
          <p>{escape(profile.get("college", ""))} · Syllabus, question bank and unit practice</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    selected_course_id = st.session_state.get("aktu_course_id")
    if selected_course_id is None:
        _render_course_catalog()
    else:
        _render_course_detail(user, selected_course_id)
