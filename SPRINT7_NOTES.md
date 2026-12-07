# Sprint 7 (US20, US21, US22) — done. Project complete: 22 of 22 stories, 100 of 100 story points

Checks: `python test_sprint7.py` → **64 of 64** (incl. Profile 2.0 and the course catalog) (it also re-runs Sprint 4, 5 and 6 tests: 28 + 26 + 23).
Mobile check: `python check_mobile.py` → **63 of 63** page views fit (21 pages × laptop 1280 px, phone 390 px, small phone 320 px).
Deployment check: `python verify_deploy.py <address>` → 4 of 4.

## US20 – End-to-end testing & bug fixing (Sailaubek Darkhan, 6 SP)
- **Full flows, not single stories.** A brand-new student goes through registration → login → profile → quiz → dashboard →
  recommendations → study plan → assistant. Then the test checks that the data agree across pages: the same quiz % appears
  on the result page, dashboard, recommendations and in the assistant's answer, and Recursion is the plan's first topic.
  Instructor → admin → student: upload → pending → approve → notification + recommendation + file → rating seen by the
  instructor; a new quiz notifies the student; analytics counts the attempt without names. Admin: deactivate → blocked → activate.
- **Backlog re-check:** every story was compared with its QA sheet. Three gaps were found and fixed: US1 learning goals,
  a course and a topic are now required (form keeps the input on error); US2 dashboard shows progress and remaining topics
  per course and an empty state; US4 the student selects a topic on Recommendations and gets "no materials found yet" if there are none.
  The re-check also found B17: since Sprint 5 the dashboard always showed 0 completed materials.
- **Bug log:** `BUG_LOG.md`, 20 bugs with severity, story, owner, status and the check that verifies the fix.
  Critical: B1 a second upload with the same file name overwrote the first file; B3 login failed when the e-mail was typed
  in another letter case; B8 the tables were not created when the server is started by gunicorn.
- **Release gate:** `test_sprint7.py` reads the bug log; any Critical or Major bug that is not `Verified` prints
  `RELEASE BLOCKED` and fails the run (QA scenario "Critical bug blocks release").
- **Regression:** the Sprint 4–6 test files are run again from `test_sprint7.py`; all 77 checks still pass.

## US21 – Deploy system to a shared server (Bakhytuly Zhaksylyk, 5 SP)
- `DATA_DIR` holds `app.db` and `uploads/` → put it on a persistent disk; data survive restarts and redeploys.
- First start on an empty disk: the demo database is copied there and tables are created on the first request
  (works under gunicorn, which never runs `__main__`).
- `SECRET_KEY` from the environment, debug off on the server, upload limit 20 MB, secure session cookie on HTTPS.
- `/healthz` → 200 with version and code fingerprint, 503 if the database is lost (+ an error line in the server log).
- Files: `Procfile`, `render.yaml` (web service + 1 GB disk + health check), `Dockerfile` (volume `/data`),
  `pythonanywhere_wsgi.py` (free plan), `.env.example`, step-by-step guide `DEPLOY.md`.
- `verify_deploy.py <url>`: health check, same code fingerprint as the tested folder, login page reachable from outside,
  demo student can sign in.
- Tested with a real server process: first start on an empty disk, then data created (material + file + quiz result),
  server stopped and started again → everything is still there.

## US22 – Final UI polish & responsive pass (Nurtileu Abdilda, 4 SP)
- One shared style pass in `static/style.css` (Sprint 7 section): spacing, type scale, focus outlines, hover states, footer,
  current page underlined in the menu. No web fonts, so the layout does not jump after loading.
- Phone layout: the menu folds into a button (with a red dot for unread items), tables scroll sideways inside their card
  with a "scroll the table sideways →" hint, the week plan is one column, the dashboard plan button no longer overlaps,
  the assistant shows the conversation first, input fields use 16 px text (no zoom on iPhone).
- Before: 8 of 34 page views were wider than a phone screen. After: 0 of 51, including a 320 px screen.
- Before/after screenshots: `screenshots/before_after/`, all pages after the pass: `screenshots/after/`.
- No functionality was changed: all Sprint 4–6 checks pass after the polish.

## Demo script (≈4 min)
1. Show `python test_sprint7.py` → `64 of 64 checks pass` (it runs all earlier sprints too).
2. Open `BUG_LOG.md`: B1 / B3 as examples of Critical bugs and how they were verified.
3. Log in with **capital letters** `STUDENT.DEMO@SDU.EDU.KZ` → it works now (B3).
4. Open the site on a phone (or DevTools → phone size): menu button, dashboard, plan, assistant, admin users table.
5. Show `/healthz` and run `python verify_deploy.py <address>` → 4 of 4, the server runs exactly the tested code.
6. If the server is deployed: restart it in the hosting panel and show that the materials and quiz results are still there.

## After Sprint 7: design v2 and Profile 2.0
- New look for the whole platform (navy sidebar, white cards, orange accent), same pages and functions; all earlier tests pass.
- Profile page with photo upload, About me, study info, contacts, statistics and achievements (`profile.html`), the form moved
  to `profile_edit.html` ("Edit profile"). New columns in `student_profile` are added by the migration in `init_db()`.
- Photo safety: only real PNG / JPG / WEBP (checked by the first bytes), max 5 MB, random file name, visible only to logged-in
  users; contacts are stored as handles, links are built by the app (no `javascript:` links).

## Course catalog and clean demo data
- 10 IT courses (30 topics, 58 lessons, 30 quizzes): catalog → course page with syllabus → lesson page (lesson text, link to a free
  official course, step x of y, Next / Back) → topic quiz. Enrol / leave course, progress per course, "Continue" button.
- Lesson texts and quizzes are our own; each lesson links to a free official course (CS50, MIT OCW, MDN, Khan Academy, OSTEP, ...).
- Lesson texts are rendered by a small safe renderer (everything HTML-escaped first) — no script injection.
- Demo database cleaned: only the student, instructor and admin demo accounts remain. Login page without demo passwords,
  with "Forgot password?" (admin issues a temporary password from the Users page) and a sign-up link.
