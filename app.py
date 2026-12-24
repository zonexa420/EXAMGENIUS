from html import escape
from pathlib import Path

import streamlit as st

from core.analytics import build_topic_performance, get_performance_insights
from core.aktu_ui import render_aktu_dashboard, render_aktu_page
from core.auth import authenticate, register_user
from core.quiz import render_quiz
from database.aktu_db import get_aktu_courses, get_aktu_question_coverage
from database.db import (
    get_exam_history,
    get_exam_review,
    get_subject_results,
    get_user_summary,
    initialize_database,
)
from pages.admin_ui import render_admin
from core.notes_ui import render_notes_to_exam
from utils.charts import render_score_chart, render_subject_chart, render_topic_chart

CSS_PATH = Path(__file__).resolve().parent / "assets" / "style.css"


st.set_page_config(
    page_title="ExamGenius AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="auto",
)

with open(CSS_PATH, encoding="utf-8") as css_file:
    st.markdown(f"<style>{css_file.read()}</style>", unsafe_allow_html=True)

initialize_database()


def render_site_footer():
    st.markdown(
        '<footer class="site-footer">Designed &amp; Developed by Akshay Tripathi'
        '<span>ExamGenius AI · Founder &amp; Developer</span></footer>',
        unsafe_allow_html=True,
    )


def show_login():
    story, auth = st.columns([1.05, 0.95], gap="large", vertical_alignment="center")
    with story:
        st.markdown(
            """
            <section class="auth-promo">
              <div class="auth-brand"><span class="auth-brand-icon">✦</span> EXAMGENIUS AI</div>
              <div class="eyebrow">YOUR PERSONAL LEARNING STUDIO</div>
              <h1>Make every study session count.</h1>
              <p>Practice with purpose, see your progress, and build confidence one exam at a time.</p>
              <div class="auth-feature"><span>01</span><div><b>Practice that adapts</b><small>Choose a subject and focus on the skills you want to sharpen.</small></div></div>
              <div class="auth-feature"><span>02</span><div><b>Progress you can see</b><small>Understand your results with clear, topic-level analytics.</small></div></div>
              <div class="auth-feature"><span>03</span><div><b>Built for focused learning</b><small>Timed exams, helpful explanations, and a local question bank.</small></div></div>
              <div class="auth-footnote">LOCAL-FIRST · NO EXTERNAL AI API REQUIRED</div>
              <div class="auth-creator">Created &amp; Developed by Akshay Tripathi</div>
            </section>
            """,
            unsafe_allow_html=True,
        )
    with auth:
        with st.container(border=True):
            st.markdown(
                """
                <div class="auth-panel-heading">
                  <div class="eyebrow">WELCOME TO YOUR WORKSPACE</div>
                  <h2>Pick up where you left off.</h2>
                  <p>Sign in or create a free student account.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            login_tab, register_tab = st.tabs(["Sign in", "Create account"])

            with login_tab:
                with st.form("login_form"):
                    email = st.text_input("Email", placeholder="you@example.com")
                    password = st.text_input("Password", type="password")
                    submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
                if submitted:
                    user = authenticate(email, password)
                    if user:
                        st.session_state.user = user
                        st.rerun()
                    st.error("Email or password is incorrect.")

            with register_tab:
                with st.form("register_form"):
                    name = st.text_input("Full name")
                    email = st.text_input("Email address", key="register_email")
                    password = st.text_input("Password", type="password", key="register_password")
                    confirm = st.text_input("Confirm password", type="password")
                    submitted = st.form_submit_button(
                        "Create student account",
                        type="primary",
                        use_container_width=True,
                    )
                if submitted:
                    if password != confirm:
                        st.error("The passwords do not match.")
                    else:
                        success, message = register_user(name, email, password)
                        if success:
                            st.success(message + " You can now sign in.")
                        else:
                            st.error(message)

def go_to_practice():
    st.session_state.navigation = "Practice exam"
    st.session_state.navigation_radio = "Practice exam"


def render_page_header(eyebrow, title, description):
    st.markdown(
        f"""
        <div class="page-heading">
          <div class="eyebrow">{escape(eyebrow)}</div>
          <h1>{escape(title)}</h1>
          <p>{escape(description)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_dashboard(user):
    first_name = escape(user["name"].split()[0])
    st.markdown(
        f"""
        <section class="dashboard-hero">
          <div>
            <div class="eyebrow">YOUR LEARNING OVERVIEW</div>
            <h1>Welcome back, {first_name} <span>✦</span></h1>
            <p>A little progress each day adds up to big results.</p>
          </div>
          <div class="hero-badge">✧ &nbsp; Learn with intention</div>
        </section>
        """,
        unsafe_allow_html=True,
    )
    summary = get_user_summary(user["id"])
    col1, col2, col3 = st.columns(3)
    col1.metric("EXAMS COMPLETED", summary["exam_count"], help="Your saved, completed attempts")
    col2.metric("AVERAGE SCORE", f"{summary['average_percentage']:.1f}%")
    col3.metric("QUESTIONS ANSWERED", summary["questions_answered"])

    history = get_exam_history(user["id"])
    if history:
        left, right = st.columns([1.3, 1])
        with left:
            with st.container(border=True):
                st.subheader("Score progression")
                st.caption("Your results across completed exams")
                render_score_chart(history)
        with right:
            with st.container(border=True):
                st.subheader("Subject mastery")
                st.caption("Accuracy across your selected subjects")
                render_subject_chart(get_subject_results(user["id"]))
        topics = build_topic_performance(user["id"])
        if topics:
            with st.container(border=True):
                st.subheader("Topic-level progress")
                st.caption("Find the topics where a little more practice can help most.")
                render_topic_chart(topics)
        insights = get_performance_insights(user["id"])
        with st.container(border=True):
            st.subheader("Your next best step")
            if insights["weak_topics"]:
                priority = list(insights["weak_topics"].items())[:3]
                st.write("Focus your next revision session on:")
                st.markdown(" · ".join(f"**{topic}** ({score:.0f}%)" for topic, score in priority))
            else:
                st.write("Keep your momentum going with a mixed-topic practice exam.")
            st.button(
                "Start a practice exam",
                type="primary",
                on_click=go_to_practice,
                key="dashboard_practice",
            )
        with st.container(border=True):
            st.subheader("Recent examinations")
            recent = list(reversed(history[-3:]))
            st.dataframe(
                [
                    {
                        "Exam": row["title"],
                        "Date": row["completed_at"],
                        "Score": f'{row["percentage"]:.1f}%',
                        "Questions": row["total_questions"],
                    }
                    for row in recent
                ],
                use_container_width=True,
                hide_index=True,
            )
    else:
        with st.container(border=True):
            st.subheader("Your learning journey starts here")
            st.write(
                "Choose a subject, take a short practice exam, and your dashboard will "
                "start tracking your progress automatically."
            )
            st.button(
                "Explore practice exams",
                type="primary",
                on_click=go_to_practice,
                key="first_exam_cta",
            )
    st.divider()
    render_aktu_dashboard()
    st.caption("Created & Developed by Akshay Tripathi · Founder & Developer")


def render_about():
    render_page_header(
        "ABOUT THE PLATFORM",
        "About ExamGenius AI",
        "ExamGenius AI is an AI-powered university examination preparation platform "
        "founded and developed by Akshay Tripathi.",
    )
    left, right = st.columns([1.25, 0.75], gap="large")
    with left:
        with st.container(border=True):
            st.subheader("A focused university learning platform")
            st.write(
                "ExamGenius AI brings syllabus-aligned practice, timed examinations, "
                "answer explanations, and performance tracking into one local-first "
                "study workspace."
            )
            st.caption(
                "Project content is independently authored for practice and is not "
                "presented as official AKTU previous-year questions."
            )
    with right:
        with st.container(border=True):
            st.markdown('<div class="creator-profile-mark">✦</div>', unsafe_allow_html=True)
            st.markdown("### Akshay Tripathi")
            st.write("**Founder & Developer**")
            st.caption("Creator of ExamGenius AI")

    courses = get_aktu_courses()
    coverage = get_aktu_question_coverage()
    totals = {
        "mcq_count": sum(row["mcq_count"] for row in coverage),
        "short_count": sum(row["short_count"] for row in coverage),
        "long_count": sum(row["long_count"] for row in coverage),
        "missing_mcqs": sum(row["missing_mcqs"] for row in coverage),
        "missing_short": sum(row["missing_short"] for row in coverage),
        "missing_long": sum(row["missing_long"] for row in coverage),
    }
    st.subheader("AKTU Semester I question-bank coverage")
    st.caption(
        f'{len(courses)} course options · {len(coverage)} unit/module groupings. '
        "Alternative course paths are listed separately. Counts include active "
        "MCQs and written items mapped to the displayed unit."
    )
    cols = st.columns(3)
    cols[0].metric("MCQs", f'{totals["mcq_count"]:,}', f'{totals["missing_mcqs"]:,} still needed')
    cols[1].metric("Short answers", f'{totals["short_count"]:,}', f'{totals["missing_short"]:,} still needed')
    cols[2].metric("Long answers", f'{totals["long_count"]:,}', f'{totals["missing_long"]:,} still needed')
    complete_units = sum(row["targets_met"] for row in coverage)
    st.caption(
        f"{complete_units} of {len(coverage)} unit/module groupings currently meet "
        "all three minimums."
    )
    st.caption(
        "Targets per unit: 30 MCQs, 15 short answers, and 15 long answers. "
        "General Proficiency has no unit/topic breakdown in the syllabus PDF and "
        "is therefore not counted as a unit in this report."
    )
    courses_without_units = [course for course in courses if course["unit_count"] == 0]
    if courses_without_units:
        unstructured_courses = " · ".join(
            f'{course["course_code"]} · {course["course_name"]}'
            for course in courses_without_units
        )
        st.caption(
            f"Listed without official units/topics (no per-unit target applied): "
            f"{unstructured_courses}."
        )
    with st.expander("Full subject- and unit-wise counts", expanded=True):
        st.dataframe(
            [
                {
                    "Course": f'{row["course_code"]} · {row["course_name"]}',
                    "Course option": row["choice_label"],
                    "Unit": f'{row["unit_kind"]} {row["unit_number"]} · {row["unit_title"]}',
                    "MCQs": row["mcq_count"],
                    "MCQs missing": row["missing_mcqs"],
                    "Short": row["short_count"],
                    "Short missing": row["missing_short"],
                    "Long": row["long_count"],
                    "Long missing": row["missing_long"],
                    "Targets met": "Yes" if row["targets_met"] else "No",
                }
                for row in coverage
            ],
            use_container_width=True,
            hide_index=True,
        )


def render_history(user):
    render_page_header(
        "YOUR ACTIVITY",
        "Examination history",
        "Review your completed practice sessions and track your progress over time.",
    )
    selected_exam_id = st.session_state.get("review_exam_id")
    if selected_exam_id is not None:
        if st.button("← Back to examination history", key="back_to_exam_history"):
            st.session_state.pop("review_exam_id", None)
            st.rerun()
        try:
            review = get_exam_review(user["id"], selected_exam_id)
        except ValueError as error:
            st.error(f"Could not load this exam review: {error}")
            return

        st.markdown(
            f"""
            <section class="result-hero">
              <div class="eyebrow">SAVED EXAM ATTEMPT · {review["total_questions"]} QUESTIONS</div>
              <h1>{escape(review["title"])}</h1>
              <p>Completed {escape(review["completed_at"])}</p>
            </section>
            """,
            unsafe_allow_html=True,
        )
        score_col, percentage_col, correct_col, incorrect_col = st.columns(4)
        score_col.metric(
            "TOTAL SCORE", f'{review["score"]:.2f} / {review["max_score"]:.0f}'
        )
        percentage_col.metric("PERCENTAGE", f'{review["percentage"]:.1f}%')
        correct_col.metric(
            "CORRECT ANSWERS",
            f'{review["correct_count"]} / {review["total_questions"]}',
        )
        incorrect_col.metric("INCORRECT ANSWERS", review["incorrect_count"])
        if review["unanswered_count"]:
            st.caption(f'{review["unanswered_count"]} question(s) were left unanswered.')

        for index, answer in enumerate(review["answers"], start=1):
            status_class = "review-correct" if answer["is_correct"] else "review-incorrect"
            if answer["selected_option"] is None:
                status_class = "review-unanswered"
                status_label = "Unanswered"
            else:
                status_label = "Correct" if answer["is_correct"] else "Incorrect"
            with st.container(border=True, key=f'history_review_{review["id"]}_{index}'):
                st.markdown(
                    f'<div class="exam-question-label">QUESTION {index:02d} '
                    f'OF {review["total_questions"]:02d}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f'<div class="{status_class} history-review-status">{status_label}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f'<div class="exam-question-text">{escape(answer["question_text"])}</div>',
                    unsafe_allow_html=True,
                )
                st.caption(
                    f'{escape(answer["subject_name"])} · {escape(answer["topic_name"])}'
                )
                for option in answer["options"]:
                    option_class = "neutral"
                    if option["is_correct"]:
                        option_class = "correct"
                    elif option["is_selected"]:
                        option_class = "incorrect"
                    labels = []
                    if option["is_selected"]:
                        labels.append("Your answer")
                    if option["is_correct"]:
                        labels.append("Correct answer")
                    label_html = (
                        f'<span class="history-answer-label">{escape(" · ".join(labels))}</span>'
                        if labels
                        else ""
                    )
                    st.markdown(
                        f'<div class="history-answer-choice {option_class}">'
                        f'<span class="history-answer-key">{option["key"]}.</span>'
                        f'<span class="history-answer-text">{escape(option["text"])}</span>'
                        f'{label_html}</div>',
                        unsafe_allow_html=True,
                    )
                st.markdown("**Explanation**")
                if answer["explanation"] and answer["explanation"].strip():
                    st.write(answer["explanation"])
                else:
                    st.caption("No explanation was saved for this question.")
        return

    history = get_exam_history(user["id"])
    if not history:
        st.info("Your completed examinations will appear here.")
        return
    for attempt in reversed(history):
        with st.container(border=True, key=f'history_attempt_{attempt["id"]}'):
            title_col, score_col, percentage_col, review_col = st.columns(
                [2.4, 1, 1, 1.1]
            )
            title_col.markdown(f'**{escape(attempt["title"])}**')
            title_col.caption(attempt["completed_at"])
            score_col.metric(
                "SCORE", f'{attempt["score"]:.2f} / {attempt["max_score"]:.0f}'
            )
            percentage_col.metric("RESULT", f'{attempt["percentage"]:.1f}%')
            if review_col.button(
                "Review answers",
                key=f'review_exam_{attempt["id"]}',
                use_container_width=True,
            ):
                st.session_state.review_exam_id = attempt["id"]
                st.rerun()
            st.caption(f'{attempt["total_questions"]} question(s) in this attempt')
    render_score_chart(history)


def main():
    if "user" not in st.session_state:
        show_login()
        render_site_footer()
        return

    user = st.session_state.user
    active_exam = "active_exam" in st.session_state
    if active_exam:
        st.markdown(
            "<style>section[data-testid='stSidebar']{display:none!important}"
            "[data-testid='stMainBlockContainer']{max-width:980px;padding-top:2rem}</style>",
            unsafe_allow_html=True,
        )
        selected = "Practice exam"
    else:
        if "navigation" not in st.session_state:
            st.session_state.navigation = "Dashboard"
        if "navigation_radio" not in st.session_state:
            st.session_state.navigation_radio = st.session_state.navigation
        with st.sidebar:
            st.markdown('<div class="brand-mark">✦</div>', unsafe_allow_html=True)
            st.title("ExamGenius")
            st.caption("LEARN · PRACTICE · GROW")
            st.divider()
            st.caption(f'{user["name"]} · {user["role"].title()}')
            pages = [
                "Dashboard",
                "AKTU Semester I",
                "About ExamGenius",
                "Practice exam",
                "Exam history",
                "Insights",
            ]
            if user["role"] == "student":
                pages.insert(2, "Notes-to-Exam")
            if user["role"] == "admin":
                pages.append("Admin")
            if st.session_state.navigation not in pages:
                st.session_state.navigation = "Dashboard"
            if st.session_state.navigation_radio not in pages:
                st.session_state.navigation_radio = st.session_state.navigation
            selected = st.radio(
                "Navigation",
                pages,
                key="navigation_radio",
                label_visibility="collapsed",
            )
            st.session_state.navigation = selected
            st.session_state.page = selected
            if st.button("Sign out", use_container_width=True):
                st.session_state.clear()
                st.rerun()

    if selected == "Dashboard":
        render_dashboard(user)
    elif selected == "AKTU Semester I":
        render_aktu_page(user)
    elif selected == "About ExamGenius":
        render_about()
    elif selected == "Practice exam":
        render_quiz(user)
    elif selected == "Notes-to-Exam":
        render_notes_to_exam(user)
    elif selected == "Exam history":
        render_history(user)
    elif selected == "Insights":
        render_page_header(
            "PERSONALIZED ANALYTICS",
            "Performance insights",
            "Turn recent results into a clear, practical revision plan.",
        )
        insights = get_performance_insights(user["id"])
        if insights["exam_count"] == 0:
            st.info("Complete an exam to unlock personalized insights.")
            render_site_footer()
            return
        left, right = st.columns(2)
        left.metric("Average score", f'{insights["average_percentage"]:.1f}%')
        right.metric("Completed exams", insights["exam_count"])
        if insights["weak_topics"]:
            st.subheader("Topics to revisit")
            for topic, score in insights["weak_topics"].items():
                st.write(f"**{topic}** — {score:.0f}% accuracy")
        else:
            st.success("No clear weak topic yet. Keep practicing to build a more complete profile.")
        st.subheader("Personalized practice suggestions")
        for recommendation in insights["recommendations"]:
            st.write(f"- {recommendation}")
        if insights["ml_prediction"] is not None:
            st.subheader("Exploratory ML trend estimate")
            st.metric("Estimated next exam score", f'{insights["ml_prediction"]:.1f}%')
            st.caption(
                "A scikit-learn linear regression was fitted to your past exam scores. "
                "This is an experimental trend estimate, not a guaranteed outcome."
            )
        else:
            st.info(
                f'An ML trend estimate will appear after at least 3 exams; '
                f'you have {insights["exam_count"]}. Topic suggestions above use '
                "transparent rule-based analysis."
            )
        topics = build_topic_performance(user["id"])
        if topics:
            render_topic_chart(topics)
    elif selected == "Admin":
        render_admin(user)

    render_site_footer()


main()
