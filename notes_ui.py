import time

import streamlit as st

from core.pdf_notes import (
    InsufficientSourceContentError,
    PDFExtractionError,
    extract_pdf_text,
    generate_grounded_questions,
)
from database.db import (
    create_exam,
    create_note_document,
    get_subjects,
    get_topics,
    save_note_questions,
)


def render_notes_to_exam(user):
    """Render the authenticated student's local PDF exam builder."""
    st.markdown(
        """
        <div class="page-heading">
          <div class="eyebrow">NOTES-TO-EXAM STUDIO</div>
          <h1>Turn your study notes into practice</h1>
          <p>Upload a text-based PDF and build a timed quiz from definitions explicitly stated in it.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.info(
        "Generation runs locally and uses no AI API. Questions are created only from "
        "explicit definitions in your notes; scanned PDFs need OCR, which is not included."
    )
    uploaded_file = st.file_uploader(
        "Upload study notes",
        type=["pdf"],
        help="PDF only, up to 10 MB and 100 pages. The PDF itself is not saved to disk.",
        key="notes_pdf_upload",
    )
    if uploaded_file is None:
        return

    try:
        extracted = extract_pdf_text(uploaded_file.name, uploaded_file.getvalue())
    except PDFExtractionError as error:
        st.error(str(error))
        return

    document = create_note_document(
        user["id"],
        extracted.filename,
        extracted.sha256,
        len(extracted.text),
    )
    st.session_state.notes_to_exam_source = {
        "document_id": document["id"],
        "sha256": extracted.sha256,
        "text": extracted.text,
        "filename": extracted.filename,
        "page_count": extracted.page_count,
        "character_count": len(extracted.text),
    }
    st.success(
        f"Ready: {extracted.filename} · {extracted.page_count} page(s) · "
        f"{len(extracted.text):,} characters extracted."
    )

    subjects = get_subjects()
    if not subjects:
        st.error("There are no subjects configured. Ask an admin to add a subject first.")
        return
    subject = st.selectbox("Subject", subjects, format_func=lambda item: item["name"])
    topics = get_topics(subject["id"])
    if not topics:
        st.error("There are no topics for this subject. Ask an admin to add a topic first.")
        return
    topic = st.selectbox("Topic", topics, format_func=lambda item: item["name"])
    difficulty_col, count_col = st.columns(2)
    difficulty = difficulty_col.selectbox("Difficulty", ["Easy", "Medium", "Hard"])
    count = count_col.selectbox("Question count", [10, 20, 30, 50])
    duration = st.number_input(
        "Time limit (minutes)",
        min_value=5,
        max_value=120,
        value=max(10, count),
        step=5,
    )
    st.caption(
        "The difficulty setting is saved with the attempt; this offline generator does not "
        "invent or rewrite facts to artificially change their difficulty."
    )
    if st.button(
        "Generate and start timed exam",
        type="primary",
        use_container_width=True,
        key="generate_notes_exam",
    ):
        progress = st.progress(0)
        progress_label = st.empty()
        progress_label.caption("Preparing the question set")

        def update_progress(percent, message):
            progress.progress(percent)
            progress_label.caption(message)

        try:
            questions = generate_grounded_questions(
                extracted.text,
                int(count),
                difficulty,
                progress_callback=update_progress,
            )
        except InsufficientSourceContentError as error:
            st.error(str(error))
            st.caption(
                "Only distinct definition-style statements with enough separate note-derived "
                "alternatives are used. Add more text rather than relying on invented questions."
            )
            return

        saved_questions = save_note_questions(
            user["id"], document["id"], topic["id"], questions
        )
        duration_seconds = int(duration) * 60
        title = f'Notes exam · {subject["name"]} · {topic["name"]}'
        exam_id = create_exam(
            user["id"], title, duration_seconds, 0, len(saved_questions)
        )
        st.session_state.active_exam = {
            "id": exam_id,
            "questions": saved_questions,
            "deadline": time.time() + duration_seconds,
            "duration_seconds": duration_seconds,
            "title": title,
            "negative_marking": 0.0,
            "source_document_id": document["id"],
        }
        st.session_state.navigation = "Practice exam"
        st.rerun()
