import pandas as pd
import streamlit as st

from database.db import (
    add_subject,
    add_topic,
    delete_question,
    get_admin_exam_history,
    get_admin_statistics,
    get_global_exam_statistics,
    get_questions,
    get_students,
    get_subjects,
    get_topics,
    save_question,
)


def render_admin(user):
    if user.get("role") != "admin":
        st.error("Admin access is required.")
        return
    st.title("Admin dashboard")
    stats = get_admin_statistics()
    cols = st.columns(4)
    cols[0].metric("Students", stats["students"])
    cols[1].metric("Active questions", stats["questions"])
    cols[2].metric("Completed exams", stats["exams"])
    cols[3].metric("Average score", f'{stats["average"]:.1f}%')

    questions_tab, catalog_tab, exams_tab, students_tab = st.tabs(
        ["Question bank", "Subjects & topics", "Exam attempts", "Students & statistics"]
    )
    with questions_tab:
        all_questions = get_questions(active_only=False)
        labels = ["Create new question"] + [
            f'{q["id"]}: {q["subject_name"]} / {q["topic_name"]} — {q["question_text"][:55]}'
            for q in all_questions
        ]
        selected_label = st.selectbox("Select a question to edit", labels)
        selected = all_questions[labels.index(selected_label) - 1] if selected_label != labels[0] else None
        subjects = get_subjects()
        subject_names = [subject["name"] for subject in subjects]
        default_subject_index = (
            subject_names.index(selected["subject_name"]) if selected else 0
        )
        subject = st.selectbox("Subject", subjects, index=default_subject_index, format_func=lambda item: item["name"], key="question_subject")
        topics = get_topics(subject["id"])
        topic_names = [entry["name"] for entry in topics]
        default_topic_index = topic_names.index(selected["topic_name"]) if selected else 0
        topic = st.selectbox("Topic", topics, index=default_topic_index, format_func=lambda item: item["name"], key="question_topic")
        with st.form("question_editor"):
            text = st.text_area("Question", value=selected["question_text"] if selected else "")
            options_default = selected["options"] if selected else ["", "", "", ""]
            option_a = st.text_input("Option A", value=options_default[0])
            option_b = st.text_input("Option B", value=options_default[1])
            option_c = st.text_input("Option C", value=options_default[2])
            option_d = st.text_input("Option D", value=options_default[3])
            correct = st.selectbox(
                "Correct option", list("ABCD"),
                index=list("ABCD").index(selected["correct_option"]) if selected else 0,
            )
            explanation = st.text_area("Explanation", value=selected["explanation"] if selected else "")
            difficulty = st.selectbox(
                "Difficulty", ["Easy", "Medium", "Hard"],
                index=["Easy", "Medium", "Hard"].index(selected["difficulty"]) if selected else 0,
            )
            save = st.form_submit_button("Save question", type="primary")
        if save:
            try:
                save_question(
                    topic["id"], text, [option_a, option_b, option_c, option_d],
                    correct, explanation, difficulty,
                    selected["id"] if selected else None,
                )
                st.success("Question saved.")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not save this question: {exc}")
        if selected and st.button("Delete selected question", type="secondary"):
            try:
                delete_question(selected["id"])
                st.success("Question deleted.")
                st.rerun()
            except Exception as exc:
                st.error(f"Question could not be deleted. It may already be used in an exam: {exc}")

    with catalog_tab:
        st.subheader("Add a subject")
        with st.form("add_subject"):
            subject_name = st.text_input("Subject name", key="new_subject")
            subject_submit = st.form_submit_button("Add subject")
        if subject_submit:
            try:
                if len(subject_name.strip()) < 2:
                    raise ValueError("Subject name must have at least 2 characters.")
                add_subject(subject_name)
                st.success("Subject added.")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not add subject: {exc}")

        st.subheader("Add a topic")
        subjects = get_subjects()
        with st.form("add_topic"):
            parent = st.selectbox("Parent subject", subjects, format_func=lambda item: item["name"])
            topic_name = st.text_input("Topic name")
            topic_submit = st.form_submit_button("Add topic")
        if topic_submit:
            try:
                if len(topic_name.strip()) < 2:
                    raise ValueError("Topic name must have at least 2 characters.")
                add_topic(parent["id"], topic_name)
                st.success("Topic added.")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not add topic: {exc}")

    with exams_tab:
        st.subheader("Exam attempts")
        st.caption("Review submitted results and exams that are still in progress.")
        attempts = get_admin_exam_history()
        if attempts:
            status_filter = st.selectbox(
                "Show attempts",
                ["All attempts", "Completed", "In progress"],
                key="admin_exam_status",
            )
            for attempt in attempts:
                attempt["status"] = "Completed" if attempt["completed_at"] else "In progress"
            if status_filter != "All attempts":
                attempts = [row for row in attempts if row["status"] == status_filter]
            columns = [
                "id", "student", "email", "title", "status", "started_at",
                "completed_at", "answered_count", "total_questions", "percentage",
            ]
            table = pd.DataFrame(attempts, columns=columns)
            table = table.rename(
                columns={
                    "id": "Attempt",
                    "student": "Student",
                    "email": "Email",
                    "title": "Exam",
                    "status": "Status",
                    "started_at": "Started",
                    "completed_at": "Submitted",
                    "answered_count": "Answered",
                    "total_questions": "Questions",
                    "percentage": "Score (%)",
                }
            )
            st.dataframe(table, use_container_width=True, hide_index=True)
            st.caption(
                "In-progress attempts are listed for monitoring; the exam timer and final "
                "submission remain controlled by the student exam session."
            )
        else:
            st.info("Exam attempts will appear here after a student starts an exam.")

    with students_tab:
        students = get_students()
        st.subheader("Registered students")
        if students:
            st.dataframe(pd.DataFrame(students), use_container_width=True, hide_index=True)
        statistics = get_global_exam_statistics()
        st.subheader("Average performance by subject")
        if statistics:
            st.bar_chart(pd.DataFrame(statistics).set_index("subject")["average_percentage"])
        else:
            st.info("Subject statistics will appear once students complete exams.")
