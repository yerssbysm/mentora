# Shared bug log — Sprint 7 (US20)

Found during the end-to-end run-through of Sprints 1–6 (6 December 2026), the mobile check for US22 and a re-check of every story against its QA sheet in the backlog.
**Release rule:** a Critical or Major bug blocks the release until its status is `Verified`.
`test_sprint7.py` reads this table and prints `RELEASE BLOCKED` if any such bug is not verified.

Severity: **Critical** = data loss, broken login or the system does not start · **Major** = crash, security hole or a page that cannot be used · **Minor** = wrong behaviour with a workaround or a cosmetic problem.

| ID | Severity | Story | Description (steps → actual result) | Owner | Status | Verified by |
|---|---|---|---|---|---|---|
| B1 | Critical | US3 | Two instructors upload different files with the same name (e.g. `notes.pdf`) → the second file silently overwrites the first, and the first material now opens the wrong file. | Nurtileu Abdilda | Verified | test_sprint7: US20 B1 |
| B2 | Major | US3 | Upload a file whose name has only Cyrillic letters (e.g. `лекция`) → HTTP 500 crash; `Лекция.pdf` is saved as `pdf` with no name. | Nurtileu Abdilda | Verified | test_sprint7: US20 B2 |
| B3 | Critical | US1 | Register as `Case.Test@SDU.edu.kz`, then log in as `case.test@sdu.edu.kz` → "wrong email or password". The same address in other letter case also created a second account. | Sansyzbay Yergen | Verified | test_sprint7: US20 B3 |
| B4 | Minor | US1 | Registration accepts a name made only of spaces; a form without fields returns HTTP 400. | Sansyzbay Yergen | Verified | test_sprint7: US20 B4 |
| B5 | Major | US14 | A student opens `/files/<name>` of a pending or removed material (e.g. from an old notification) → the file downloads, although moderation hides it everywhere else. | Nurtileu Abdilda | Verified | test_sprint7: US20 B5 |
| B6 | Minor | US2 | `/status/<id>/completed` stores progress for a hidden or non-existing material id. | Bakhytuly Zhaksylyk | Verified | test_sprint7: US20 B6 |
| B7 | Minor | US22 | A wrong address shows the default English "404 Not Found" page without the menu. | Nurtileu Abdilda | Verified | test_sprint7: US20 B7 |
| B8 | Critical | US21 | On a server the app is started by gunicorn, which never runs `if __name__ == "__main__"` → tables are not created on an empty disk and every page fails. | Bakhytuly Zhaksylyk | Verified | test_sprint7: US21 fresh disk |
| B9 | Major | US21 | Secret key is hard-coded and the app always runs with `debug=True` (debugger open to anyone on a public server). | Bakhytuly Zhaksylyk | Verified | test_sprint7: US21 secret key |
| B10 | Major | US1 | Profile is saved with several separate commits → a database failure in the middle leaves a profile without courses or topics. | Sansyzbay Yergen | Verified | test_sprint7: US20 B10 |
| B11 | Minor | US1 | Profile form accepts course and topic ids that do not exist. | Sansyzbay Yergen | Verified | test_sprint7: US20 B10 |
| B12 | Minor | US3 | No upload size limit; a very large file fills the server disk. Now limited to 20 MB with a clear message. | Nurtileu Abdilda | Verified | test_sprint7: US20 B12 |
| B13 | Minor | US3 | If saving a material to the database fails, the uploaded file stays on disk without a material. | Nurtileu Abdilda | Verified | code review |
| B14 | Major | US22 | On a phone (390 px) 8 pages are wider than the screen because of tables: dashboard, plan, instructor, quiz creation, analytics, admin materials, admin users, recommendations. | Nurtileu Abdilda | Verified | check_mobile.py: 0 of 51 views overflow |
| B15 | Minor | US22 | On a phone the menu takes half of the screen; the "My plan" button overlaps the next card on the dashboard. | Nurtileu Abdilda | Verified | check_mobile.py + screenshots |
| B16 | Minor | US22 | On a phone the assistant shows history and context first; the conversation starts only after a long scroll. | Nurtileu Abdilda | Verified | check_mobile.py + screenshots |
| B17 | Major | US2 / US14 | Regression from Sprint 5: the dashboard always shows "Completed 0 of N" and an empty status column, even for a student with completed materials. Cause: the new moderation column `material.status` hid the progress column of the same name in the dashboard query. | Bakhytuly Zhaksylyk | Verified | test_sprint7: US20 B17, US2 QA |
| B18 | Major | US1 | Backlog re-check: QA scenario "submit without learning goals → validation error, profile not saved" failed — goals, courses and topics were optional. | Sansyzbay Yergen | Verified | test_sprint7: US1 QA |
| B19 | Major | US2 | Backlog re-check: dashboard had no completed materials / remaining topics **per course** and no empty-state message. | Bakhytuly Zhaksylyk | Verified | test_sprint7: US2 QA |
| B20 | Major | US4 | Backlog re-check: the student could not **select a topic** on the Recommendations page, and there was no "no materials found yet" message for a topic. | Muratbekuly Yerdana | Verified | test_sprint7: US4 QA |

## Known limitations (not bugs, candidates for the backlog after the semester)
- US1 constraint "use the existing university student authentication system": the project has no access to SDU's login service,
  so the system has its own login with `@sdu.edu.kz` accounts. Connecting university SSO needs access from the university IT department.
- Forms have no CSRF token; the session cookie is `SameSite=Lax`, which blocks cross-site POST requests in modern browsers.
- SQLite is fine for a course demo with a few users at a time; a larger deployment should move to PostgreSQL.
- The default admin password `admin123` should be changed after the first login on the public server.
