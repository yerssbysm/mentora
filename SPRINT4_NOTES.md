# Sprint 4 (US11, US12, US13) — done

Run: `python app.py` → http://127.0.0.1:5000
Demo student: `student.demo@sdu.edu.kz / student123` (instructor: `teacher@sdu.edu.kz / teacher123`)
Checks: `python test_sprint4.py` (runs on a copy of app.db, 28 checks)
Demo data again on a fresh DB: `python seed_sprint4_demo.py` (adds only missing demo users)

## US11 – Personalized weekly study plan (`/plan`)
- New tables: `study_plan`, `study_plan_task` (created on start, old tables untouched).
- Priority = (100 − last quiz %) + 15 difficult topic + 10 active course + 10 topic in goals. No quiz yet on a difficult topic = 50.
- Last quiz ≥ 80% → topic is mastered and not planned.
- Weekly limit = 120 min × active courses (min 2 h, max 8 h); tasks Mon–Fri, weekend free for US12.
- Per topic: up to 2 recommended materials, then the topic quiz (never before its materials).
- No quiz taken → message “complete a quiz first”; newer quiz result → “refresh the plan”; DB error → warning, old plan kept.

## US12 – Adjust study plan manually (`/plan`)
- Drag a task to another day, or pick the day in the list under the task → `POST /plan/task/<id>/move`.
- Server accepts only days 0–6 of the current week; tasks of other students / old weeks are refused.
- Skip → `status='skipped'`, task leaves the day list and appears in “Пропущенные задачи” with a “Вернуть” button.
- Every change is saved at once; DB error → warning, old plan kept. Regenerating the plan replaces manual changes (shown on the page).

## US13 – Rate and give feedback (`/material/<id>`)
- New table `material_rating`, PRIMARY KEY (user_id, material_id) + UPSERT → one rating, editable, never duplicated.
- 1–5 stars, comment up to 300 chars; confirmation message; DB error → warning, form kept.
- Ratings used live in `recommend()`: same level distance → higher-rated first (unrated = 3★). Instructor list shows the average.
