# Sprint 5 (US14, US15, US16) — done

Run: `python app.py` → http://127.0.0.1:5000
Admin: `admin@sdu.edu.kz / admin123` (created automatically if the database has no admin)
Demo student: `student.demo@sdu.edu.kz / student123`, instructor: `teacher@sdu.edu.kz / teacher123`
Checks: `python test_sprint5.py` (26 checks from the QA sheets, runs on a copy of app.db); `python test_sprint4.py` still passes (28)
Demo data on a fresh DB: `python seed_sprint5_demo.py` (runs the Sprint 4 seed too, adds only what is missing)

## US14 – Admin content management dashboard (`/admin/materials`)
- Migration: `material.status` (`pending` / `approved` / `removed`), `reviewed_by`, `reviewed_at`. Materials that existed before stay `approved`.
- Instructor uploads are now saved as `pending` → not recommended, not on the student dashboard, material page closed.
- Approve → visible at once in recommendations, the study plan and the dashboard (all queries filter `status='approved'`, no cache).
  The US9 "new material" notification now goes out on the FIRST approval, not on upload.
- Remove → gone from all recommendations and new plans; its open flags are closed as `resolved`.
- Admin only (`login_required("admin")`); students, instructors and guests are redirected. Filters by status, counters, reviewer + date.
- DB error → warning, status unchanged.

## US15 – Admin user account management (`/admin/users`)
- Migration: `users.is_active` (default 1). Search by name/email, filter by role.
- Change role (Student / Instructor / Admin) or deactivate / activate an account.
- Role and status are re-read from the DB on every request (`before_request`), so a change applies on the user's next click
  without logging out. A deactivated user is logged out at once and cannot log in again (clear message).
- An admin cannot deactivate or change their own account; the last active admin cannot be removed.
- DB error → warning, account unchanged.

## US16 – Flag low-quality material (`/material/<id>` → "Сообщить: устарел / ошибка")
- New table `material_flag` (user, material, reason, comment, status `open` / `resolved` / `dismissed`, who/when closed).
- Reason is required (outdated / incorrect / other); "other" needs a comment, max 300 chars.
- One active flag per student per material: checked in the app AND by a partial unique index
  (`UNIQUE(user_id, material_id) WHERE status='open'`). A second try shows "already flagged".
- The flag appears at once in the admin review queue (top of `/admin/materials`, most flagged first) with reasons and comments.
  Admin either removes the material or marks it fine ("Материал в порядке" → flags `dismissed`).
- Nav badge for the admin = pending uploads + materials with open flags.

## Demo script (≈3 min)
1. Instructor uploads a material → "sent for review". 2. Admin: queue shows Binary Trees Intro with 2 flags → Remove; approve "Quick Sort Step by Step".
3. Student: the new material is in Recommendations, Binary Trees Intro is gone; report Tree Traversal as outdated, try again → "already flagged".
4. Admin → Users: deactivate Aruzhan → her login is blocked; change Dias to Instructor → his next click opens the instructor panel; try to deactivate yourself → error.
