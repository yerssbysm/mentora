# Mentora — AI-Based Personalized Learning Support System, final version (Sprints 1–7, 22 of 22 user stories)

## Run
```
pip install -r requirements.txt
python app.py            # http://127.0.0.1:5000
```
The database `app.db` is included with demo data. New tables are created automatically on start.

## Interface language
The platform opens in **English**; RU / EN / KZ switch in the menu (also on the login page). Set `DEFAULT_LANG=ru` to change the start language. The choice is kept in the session, also after logout.
All interface texts are in `i18n.py` (one row per string: ru, en, kk). Course data (topics, material titles, quiz questions) is not translated.

## Accounts
The demo database has exactly three accounts. Their passwords are **not** shown on the login page — share them only with the team
and the evaluators. Change the admin password before putting the system on a public server.

| Role | Email | Password |
|---|---|---|
| Student | student.demo@sdu.edu.kz | student123 |
| Instructor | teacher@sdu.edu.kz | teacher123 |
| Admin | admin@sdu.edu.kz | admin123 |

New students register themselves on the login page ("Sign up"). Forgot password → the admin opens **Users** and presses
**Reset password**; the user signs in with the temporary password shown to the admin.

## Course catalog (10 IT courses)
Student → **Courses**: CSS 101 Introduction to Programming (Python), CSS 102 Programming Principles, CSS 202 Data Structures,
CSS 203 Algorithms, CSS 205 Object-Oriented Programming, INF 202 Web Development, INF 301 Databases, CSS 301 Operating Systems,
INF 313 Computer Networks, INF 451 Software Engineering — 30 topics, 58 lessons, 30 quizzes.
Enrol in a course, go through its lessons and quizzes in order ("Continue" always opens the next step), progress is saved.
Every lesson is our own lecture note (theory, code, key idea, practice tasks) plus a link to a **free official course** on the
same topic (CS50 / Harvard, MIT OpenCourseWare, MDN, Khan Academy, OSTEP, Pro Git, the Scrum Guide, SQLBolt ...).
Their content is not copied into the platform — we link to it. Catalog data: `course_catalog.py`, loader: `python seed_courses.py`.

For an empty database: delete `app.db`, run `python app.py` once, stop it, then `python seed_courses.py` and `python seed_profile_demo.py`.
`python cleanup_users.py` removes every account except the three demo accounts.

## What is inside
| Sprint | Stories | Pages |
|---|---|---|
| 1 | US1 profile, US2 dashboard, US3 material tagging, US4 recommendations | Profile, Dashboard, Instructor, Recommendations |
| 2 | US5 quiz creation, US6 take quiz + score, US7 adaptive difficulty | Instructor → Quizzes, Quizzes |
| 3 | US8 analytics, US9 notifications, US10 notification settings | Instructor → Analytics, Notifications |
| 4 | US11 weekly study plan, US12 move / skip tasks, US13 ratings | Study Plan, material page (“Открыть и оценить”) |
| 5 | US14 content moderation, US15 user accounts, US16 flag material | Admin → Материалы, Admin → Пользователи, material page (“Сообщить”) |
| 6 | US17 AI assistant, US18 assistant knows weak topics, US19 chat history | Student → Assistant |
| 7 | US20 end-to-end tests + bug fixing, US21 server deployment, US22 UI polish + mobile layout | all pages; `/healthz`; `DEPLOY.md` |

## Design and profile (after Sprint 7)
- **Brand:** Mentora — “Your path. Your pace.” Logo: a graduation cap with a spark (`templates/_brand.html`, favicon `static/favicon.svg`).
- **Design v2:** university-LMS look — navy sidebar with icons and menu groups, white cards on a light grey background,
  teal accent (`--accent` #0F8A7E for buttons, `--accent-bright` #12B5A6 on the navy sidebar); on a phone the sidebar slides in from the menu button. All styles are in `static/style.css` (variables at the top:
  change `--accent` or `--navy` to recolour the whole platform).
- **Profile 2.0:** profile page like LinkedIn / Coursera — cover, photo (PNG / JPG / WEBP up to 5 MB, checked by content),
  About me, faculty, major, year, group, Telegram / GitHub / LinkedIn, learning statistics, 8 achievements and the level per
  difficult topic. Editing is behind "Edit profile". Demo data: `python seed_profile_demo.py`.

## AI assistant: offline / online (Groq)
The student switches the mode on the **Assistant** page.
- **Offline** — built-in rule-based assistant, no internet or key needed.
- **Online** — a language model on **Groq** (free tier, no card): default model `openai/gpt-oss-120b`.
  1. Create a key at console.groq.com → API Keys.
  2. Put it into the file `.env` in the project folder: `GROQ_API_KEY=gsk_...` (optional `GROQ_MODEL=...`).
  3. Restart `python app.py` — the Assistant page shows "Online · Groq".
  The strict rules of the online assistant are `SYSTEM_PROMPT` in `assistant.py` (scope, data, privacy, quiz integrity,
  prompt-injection protection, style). Questions about other students are refused before anything is sent online.
  If Groq is unreachable or the free limit is reached, the student sees a warning and can switch to offline.

## Deploy to a server
See `DEPLOY.md` (PythonAnywhere free plan, Render, Docker). After deploying: `python verify_deploy.py https://<address>`.

## All checks at once
`python test_sprint7.py` — 74 checks for US20–US22. It also re-runs the Sprint 4, 5 and 6 tests and, if Playwright is
installed, the phone layout check `check_mobile.py`. Bugs found and fixed: `BUG_LOG.md`. Details: `SPRINT7_NOTES.md`.

## Sprint 6 checks
`python test_sprint6.py` — 23 checks from the QA sheets (US17, US18, US19 + languages). Runs on a copy of `app.db`.
The assistant works offline by default; with `ANTHROPIC_API_KEY` set it uses the Claude API. Details: `SPRINT6_NOTES.md`.

## Sprint 5 checks
`python test_sprint5.py` — 26 checks from the QA sheets (US14, US15, US16 + DB failure). Runs on a copy of `app.db`.
Details: `SPRINT5_NOTES.md`.

## Sprint 4 checks
`python test_sprint4.py` — 28 checks from the QA sheets (US11, US12, US13 + shared). Runs on a copy of `app.db`.
Details: `SPRINT4_NOTES.md`.
