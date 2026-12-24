# ExamGenius AI

A local-first examination and quiz platform built with Python, Streamlit, SQLite, Pandas, Plotly, and scikit-learn. The question bank, scoring, revision guidance, and trend model work without paid APIs or an internet connection after dependencies are installed.

## Features

- Student registration and sign-in with salted PBKDF2 password hashes.
- Role-gated admin dashboard for question/subject/topic management, exam-attempt monitoring, and student statistics.
- Local MCQ bank with subject, topic, difficulty, and question-count filters.
- Timed exams, automatic time-expiry submission, negative marking, and answer explanations.
- A local Notes-to-Exam workflow that extracts selectable PDF text and creates private, source-quoted practice questions.
- Exam history, score trends, and subject- and topic-level accuracy visualizations.
- Per-attempt answer review from saved SQLite answers, including the answer choices, selected and correct answers, explanations, and historical question snapshots.
- Filter-aware quiz question limits so the exam generator only offers counts supported by the selected question bank filters.
- Transparent rule-based revision suggestions.
- A genuine scikit-learn `LinearRegression` trend estimate, shown only after at least three completed exams. The estimate is exploratory and should not be treated as a guarantee.
- SQLite initialization and sample content on first launch.
- An additive AKTU 2026–27 CSE-stream Semester I catalog with alternative course paths, unit-wise syllabus, separate MCQ/short/long/important sections, scored MCQ practice, navigable timed unit exams, and student-specific progress.
- Creator branding for Akshay Tripathi, including a creator profile, a site-wide footer, and a dynamic subject/unit coverage report under **About ExamGenius**.

## Windows 11 setup (VS Code)

1. Install Python 3.10 or later and VS Code with the Python extension.
2. Open this project folder in VS Code.
3. In the VS Code terminal, create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal and activate again.
4. Install dependencies (including `pypdf` for Notes-to-Exam):

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
5. Launch the application:

   ```powershell
   streamlit run app.py
   ```

   Streamlit prints the local URL (normally `http://localhost:8501`).

6. To run the regression checks:

   ```powershell
   python -m unittest discover -s tests -v
   ```

On subsequent runs, activate `.venv` and run `streamlit run app.py` from the project directory.

## Accounts and deployment configuration

Fresh installs do not create accounts with public, predictable passwords. Students register through the app. To provision an administrator, set both `EXAMGENIUS_ADMIN_EMAIL` and `EXAMGENIUS_ADMIN_PASSWORD` in the environment before first startup. Existing accounts are not modified by this setting. For local-only demo data, set `EXAMGENIUS_DEMO_ACCOUNTS=1`; do not enable it for a public deployment.

## Database

The SQLite database is initialized automatically at `database/examgenius.db` and ignored by Git. It contains users, subjects, topics, questions, examinations, student answers, results, and topic-level performance history.

To keep the database elsewhere, set `EXAMGENIUS_DB_PATH` to an absolute file path before running Streamlit, for example:

```powershell
$env:EXAMGENIUS_DB_PATH = "C:\Users\YourName\examgenius-data\examgenius.db"
streamlit run app.py
```

The first launch inserts demo accounts and sample questions when their respective tables are empty. Back up the database file to preserve local results.

### AKTU Semester I catalog and migration

The catalog is sourced from the [official AKTU CSE-stream 2026–27 course structure and syllabus PDF](https://fms.aktu.ac.in/Resources/aktu/pdf/syllabus/Syllabus2627/CSE_Stream_AKTU_UG_B_Tech__Course_Structure_Syllabus_Evaluation_Scheme_Hyperlinked.pdf). It includes **19 course options** (including alternatives) and **90 syllabus unit/module/experiment groupings**. Each unit-bearing grouping has at least **30 MCQs, 15 short answers, and 15 long answers**, for **2,705 MCQs, 1,362 short answers, and 1,350 long answers** in the local database seed. General Proficiency has no unit/topic breakdown. Course alternatives remain visibly grouped and their credits must not be added together.

On application startup, an idempotent SQLite migration creates the academic profile/course/unit/topic and written-question tables and adds an academic-unit link for new MCQs. Existing question, exam, answer, and result records are retained. Before updating an existing database, stop Streamlit and create a backup, for example:

```powershell
Copy-Item .\database\examgenius.db "$env:USERPROFILE\examgenius-before-aktu.sqlite3"
```

Choose **AKTU Semester I** in the sidebar, or browse the full course-card catalog on the dashboard. Open a course and unit to see the syllabus, practice and score MCQs with answer explanations, browse separate short- and long-answer study guides, review syllabus-focused important questions, start a navigable timed unit exam, and view progress from saved attempts. The long-answer section displays mark values where they are assigned.

**Content notes:** General Proficiency has no unit/topic breakdown in the syllabus, so the app does not invent one. Practice questions and answer guides are locally stored, syllabus-mapped study material; they are not AKTU previous-year questions or official answer keys. “Important” means selected for syllabus coverage and revision, not a claim about exam frequency. Lab answers are study guides; follow the college laboratory manual for procedures. Alternative paths are displayed separately; the app does not infer a student's enrolled option.

## Creator and coverage report

The site identifies **Akshay Tripathi** as the **Founder & Developer** of ExamGenius AI. The signed-out landing page and student dashboard display the creator credit; a compact footer appears across the application. Open **About ExamGenius** for the profile and a live, unit-by-unit table of stored MCQs, short answers, long answers, and missing counts against the requested targets. The report counts active records linked to each official Semester I unit and keeps alternative course options separate.

## Using the application

- Register through **Create account**; new accounts receive the student role.
- Sign in and select **Practice exam**. Choose a subject, optional topic, difficulty, question count, duration, and optional negative marking.
- Submit before the countdown ends, or the exam is submitted automatically when the timer expires. Attempts and results are saved to SQLite.
- Use **Dashboard**, **Exam history**, and **Insights** to review score trends and subject/topic accuracy. In **Exam history**, select **Review answers** on any completed attempt to open its saved question-by-question review.
- Students can open **Notes-to-Exam**, upload a PDF (up to 10 MB / 100 pages), select its subject and topic, then choose Easy/Medium/Hard and 10/20/30/50 questions. The exam is timed, uses the regular answer review and scoring flow, and saves its attempt in SQLite.
- Open **AKTU Semester I** for the session-specific course catalog. The home dashboard also shows each course option. Select a subject and unit to review syllabus topics, choose an MCQ difficulty, submit a scored practice set with answer explanations, browse separate short/long/important question sections, or start a navigable timed unit exam. Completed timed exams are saved through the existing SQLite examination history.
- Sign in with the demo admin account to create, edit, or delete questions, add subjects/topics, review exam attempts, and view student statistics.

### Notes-to-Exam behavior and limitations

- PDFs are parsed locally in memory. The original PDF and extracted full text are not saved to disk; SQLite stores the uploader, filename, content hash, extraction status/character count, and generated question records.
- Questions are generated offline only from explicit definition-style statements in the document. Each question has four distinct options taken from other definitions in that same document, and its explanation quotes the source sentence. Uploaded-note questions are private to the uploading student and are not listed in the shared/admin question bank.
- The document must contain enough distinct definitions to support the selected count (10, 20, 30, or 50). If it does not, the app reports the supported count rather than padding the exam with invented facts.
- The difficulty selection is recorded, but the deterministic generator does not alter source facts to manufacture different difficulty levels.
- Scanned/image-only, encrypted, damaged, empty, over-size, and over-page-limit PDFs are rejected with an actionable message. OCR is not included; scan the notes to searchable text before uploading.

## GitHub

This project is published at [zonexa420/EXAMGENIUS](https://github.com/zonexa420/EXAMGENIUS). To publish from a local clone, use:

```powershell
git init
git add .
git commit -m "Build ExamGenius AI MVP"
git branch -M main
git remote add origin https://github.com/zonexa420/EXAMGENIUS.git
git push -u origin main
```

Never commit the SQLite database, real student data, credentials, or `.streamlit/secrets.toml`.

## Deployment

Deploy on Streamlit Community Cloud:

1. Push the project to a GitHub repository.
2. In Streamlit Community Cloud, create an app from that repository and set the main file to `app.py`.
3. Add `EXAMGENIUS_ADMIN_EMAIL` and a unique, strong `EXAMGENIUS_ADMIN_PASSWORD` to the app's Streamlit secrets before starting it if an administrator account is needed. Never use local demo credentials on a public app.
4. Streamlit installs dependencies from `requirements.txt`.
5. Treat the deployed SQLite file as ephemeral: some hosts may reset local files on restart or redeploy. For persistent multi-user production hosting, use a managed database and backups. This MVP is intended for demonstrations, not production-scale hosting.

## Project layout

```text
app.py                       Streamlit entry point and student pages
assets/style.css             Shared visual styles
core/                        Authentication, security, quiz, analytics
database/db.py               SQLite schema, seed data, and data access
database/aktu_syllabus.py    Verified AKTU course structure and syllabus content
database/aktu_db.py         Idempotent AKTU catalog seeding and queries
database/aktu_question_banks*.py Authored syllabus-mapped practice question banks
core/aktu_ui.py             Semester I catalog, subject, unit, and practice UI
models/records.py             Typed question-bank record
pages/admin_ui/__init__.py    Role-gated admin dashboard
utils/charts.py              Plotly charts
requirements.txt             Runtime dependencies
```
