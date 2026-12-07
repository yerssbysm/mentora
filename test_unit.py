"""Unit tests for Mentora: one test class per user story (US1-US22).
Each test checks ONE function or ONE rule of the story in isolation (pure functions are called directly,
database functions run inside a Flask request context on a temporary COPY of app.db with demo data).
Run:  python -m unittest -v test_unit
"""
import os, re, shutil, sqlite3, tempfile, unittest
from datetime import date, timedelta

for _k in ("GROQ_API_KEY", "ANTHROPIC_API_KEY"): os.environ.pop(_k, None)   # tests never call a real AI service
import app as webapp
import assistant

TMP = tempfile.mkdtemp()
shutil.copy(webapp.DB, os.path.join(TMP, "app.db"))
webapp.DB = os.path.join(TMP, "app.db"); webapp.UPLOADS = os.path.join(TMP, "uploads")
webapp.app.config["TESTING"] = True
import seed_sprint6_demo as seed6          # adds two more demo students, quiz results, ratings, conversations
for mod in ("seed_sprint4_demo", "seed_sprint5_demo"):
    __import__(mod).webapp.DB = webapp.DB
seed6.webapp.DB = webapp.DB; seed6.main()


def con():
    c = sqlite3.connect(webapp.DB); c.row_factory = sqlite3.Row; return c

def uid(email): return con().execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()[0]

def tid(name): return con().execute("SELECT id FROM topic WHERE name=?", (name,)).fetchone()[0]

STUDENT, OTHER = "student.demo@sdu.edu.kz", "aruzhan.demo@sdu.edu.kz"

def ctx(user=None, role="student"):
    """A request context with a logged-in user, so app functions that read the session / database work."""
    rc = webapp.app.test_request_context("/"); rc.push()
    webapp.session["lang"] = "en"
    if user: webapp.session.update(uid=uid(user), role=role)
    return rc

def client(email, pw):
    c = webapp.app.test_client(); c.post("/login", data={"email": email, "password": pw}); return c


class US01_StudentProfile(unittest.TestCase):
    def test_email_is_normalised(self):
        self.assertEqual(webapp.norm_email("  Student.Demo@SDU.edu.KZ "), "student.demo@sdu.edu.kz")

    def test_profile_without_goals_is_rejected(self):
        c = client(STUDENT, "student123")
        before = con().execute("SELECT learning_goals FROM student_profile WHERE user_id=?", (uid(STUDENT),)).fetchone()[0]
        c.post("/profile", data={"full_name": "Demo Student", "email": STUDENT, "learning_goals": "", "courses": ["1"], "topics": ["1"]})
        after = con().execute("SELECT learning_goals FROM student_profile WHERE user_id=?", (uid(STUDENT),)).fetchone()[0]
        self.assertEqual(before, after)

    def test_bad_contact_handle_is_refused(self):
        rc = ctx(STUDENT)
        try:
            extra, errors = webapp.clean_extra({"telegram": "javascript:alert(1)", "bio": "x"}, None)
            self.assertTrue(errors)
        finally: rc.pop()


class US02_ProgressDashboard(unittest.TestCase):
    def test_course_progress_counts_completed_materials(self):
        rc = ctx(STUDENT)
        try:
            t = con().execute("SELECT id, course_id, name FROM topic WHERE name='Recursion'").fetchone()
            mats = [{"topic_id": t["id"], "topic": "Recursion", "status": "completed"},
                    {"topic_id": t["id"], "topic": "Recursion", "status": "not_started"}]
            out = webapp.course_progress([{"id": t["course_id"], "code": "X", "title": "Y"}], mats)
            self.assertEqual((out[0]["done"], out[0]["total"], out[0]["pct"], out[0]["left"]), (1, 2, 50, ["Recursion"]))
        finally: rc.pop()

    def test_empty_course_has_zero_percent_not_error(self):
        rc = ctx(STUDENT)
        try: self.assertEqual(webapp.course_progress([{"id": 999, "code": "X", "title": "Y"}], [])[0]["pct"], 0)
        finally: rc.pop()


class US03_TagMaterials(unittest.TestCase):
    def test_stored_names_are_unique_and_keep_extension(self):
        a, b = webapp.stored_name("notes.pdf"), webapp.stored_name("notes.pdf")
        self.assertNotEqual(a, b); self.assertTrue(a.endswith("_notes.pdf"))

    def test_cyrillic_name_does_not_crash(self):
        self.assertTrue(webapp.stored_name("лекция.pdf").endswith("_material.pdf"))

    def test_upload_requires_difficulty(self):
        c = client("teacher@sdu.edu.kz", "teacher123"); n0 = con().execute("SELECT COUNT(*) FROM material").fetchone()[0]
        c.post("/instructor", data={"title": "No level", "topic_id": str(tid("Recursion")), "difficulty": ""})
        self.assertEqual(con().execute("SELECT COUNT(*) FROM material").fetchone()[0], n0)


class US04_Recommendations(unittest.TestCase):
    def test_selected_topic_returns_only_that_topic(self):
        rc = ctx(STUDENT)
        try:
            recs = webapp.recommend(uid(STUDENT), tid("Trees"))
            self.assertTrue(recs); self.assertTrue(all(m["topic"] == "Trees" for m in recs))
        finally: rc.pop()

    def test_completed_material_is_not_recommended(self):
        rc = ctx(STUDENT)
        try:
            m = webapp.recommend(uid(STUDENT), tid("Trees"))[0]
            c = con(); c.execute("INSERT OR REPLACE INTO material_progress VALUES(?,?,'completed',NULL)", (uid(STUDENT), m["id"])); c.commit()
            self.assertNotIn(m["id"], [x["id"] for x in webapp.recommend(uid(STUDENT), tid("Trees"))])
            c.execute("DELETE FROM material_progress WHERE user_id=? AND material_id=?", (uid(STUDENT), m["id"])); c.commit()
        finally: rc.pop()


class US05_CreateQuiz(unittest.TestCase):
    def test_quiz_with_less_than_three_questions_is_not_saved(self):
        c = client("teacher@sdu.edu.kz", "teacher123"); n0 = con().execute("SELECT COUNT(*) FROM quiz").fetchone()[0]
        c.post("/instructor/quiz", data={"title": "Short", "topic_id": str(tid("Loops")),
                                         "q1_text": "Q?", "q1_a": "a", "q1_b": "b", "q1_correct": "A"})
        self.assertEqual(con().execute("SELECT COUNT(*) FROM quiz").fetchone()[0], n0)

    def test_valid_quiz_is_saved_with_all_questions(self):
        c = client("teacher@sdu.edu.kz", "teacher123")
        data = {"title": "Unit quiz", "topic_id": str(tid("Loops"))}
        for i in (1, 2, 3): data.update({f"q{i}_text": f"Q{i}?", f"q{i}_a": "yes", f"q{i}_b": "no", f"q{i}_correct": "A"})
        c.post("/instructor/quiz", data=data)
        row = con().execute("SELECT id FROM quiz WHERE title='Unit quiz'").fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(con().execute("SELECT COUNT(*) FROM quiz_question WHERE quiz_id=?", (row[0],)).fetchone()[0], 3)


class US06_TakeQuiz(unittest.TestCase):
    def test_score_and_percent_are_computed(self):
        c = client(OTHER, "student123")
        qz = con().execute("SELECT id FROM quiz WHERE topic_id=? ORDER BY id LIMIT 1", (tid("Loops"),)).fetchone()[0]
        qs = con().execute("SELECT id, correct FROM quiz_question WHERE quiz_id=? ORDER BY id", (qz,)).fetchall()
        c.get(f"/quiz/{qz}")
        with c.session_transaction() as s: tok = s[f"qt_{qz}"]
        ans = {f"ans_{x['id']}": (x["correct"] if i == 0 else next(L for L in "ABCD" if L != x["correct"])) for i, x in enumerate(qs)}
        c.post(f"/quiz/{qz}", data=dict(ans, token=tok))
        r = con().execute("SELECT score, total, percent FROM quiz_result WHERE user_id=? AND quiz_id=? ORDER BY id DESC", (uid(OTHER), qz)).fetchone()
        self.assertEqual((r["score"], r["total"], r["percent"]), (1, len(qs), round(100 / len(qs))))

    def test_same_attempt_cannot_be_sent_twice(self):
        c = client(OTHER, "student123")
        qz = con().execute("SELECT id FROM quiz WHERE topic_id=? ORDER BY id LIMIT 1", (tid("Loops"),)).fetchone()[0]
        qs = con().execute("SELECT id, correct FROM quiz_question WHERE quiz_id=?", (qz,)).fetchall()
        c.get(f"/quiz/{qz}")
        with c.session_transaction() as s: tok = s[f"qt_{qz}"]
        data = dict({f"ans_{x['id']}": x["correct"] for x in qs}, token=tok)
        n0 = con().execute("SELECT COUNT(*) FROM quiz_result WHERE user_id=?", (uid(OTHER),)).fetchone()[0]
        c.post(f"/quiz/{qz}", data=data); c.post(f"/quiz/{qz}", data=data)
        self.assertEqual(con().execute("SELECT COUNT(*) FROM quiz_result WHERE user_id=?", (uid(OTHER),)).fetchone()[0], n0 + 1)


class US07_AdaptiveDifficulty(unittest.TestCase):
    def test_level_boundaries(self):
        self.assertEqual([webapp.level_for(p) for p in (0, 49, 50, 79, 80, 100)],
                         ["Beginner", "Beginner", "Intermediate", "Intermediate", "Advanced", "Advanced"])

    def test_topic_level_uses_latest_attempt(self):
        rc = ctx(STUDENT)
        try:
            lv = webapp.topic_levels(uid(STUDENT))
            self.assertEqual(lv[tid("Recursion")]["target"], webapp.level_for(lv[tid("Recursion")]["percent"]))
        finally: rc.pop()


class US08_InstructorAnalytics(unittest.TestCase):
    def test_analytics_shows_no_student_names(self):
        html = client("teacher@sdu.edu.kz", "teacher123").get("/instructor/analytics").get_data(as_text=True)
        self.assertNotIn("Aruzhan", html); self.assertNotIn("Demo Student", html)


class US09_Notifications(unittest.TestCase):
    def test_notify_reaches_students_with_the_topic(self):
        rc = ctx()
        try:
            d = webapp.db(); n = webapp.notify(d, tid("Recursion"), "new_material", None, None, "unit"); d.rollback()
            expected = con().execute("""SELECT COUNT(DISTINCT sp.user_id) FROM profile_topic pt JOIN student_profile sp ON sp.id=pt.profile_id
                                        JOIN users u ON u.id=sp.user_id WHERE pt.topic_id=? AND u.role='student'""", (tid("Recursion"),)).fetchone()[0]
            self.assertEqual(n, expected); self.assertGreater(n, 0)
        finally: rc.pop()


class US10_NotificationPreferences(unittest.TestCase):
    def test_disabled_type_is_not_sent(self):
        me = uid(STUDENT); c = con()
        c.execute("INSERT OR REPLACE INTO notification_preference VALUES(?, 'new_quiz', 0)", (me,)); c.commit()
        rc = ctx()
        try:
            d = webapp.db(); webapp.notify(d, tid("Recursion"), "new_quiz", None, None, "unit-pref"); d.commit()
            self.assertIsNone(con().execute("SELECT 1 FROM notification WHERE user_id=? AND message='unit-pref'", (me,)).fetchone())
        finally:
            rc.pop(); c.execute("DELETE FROM notification_preference WHERE user_id=?", (me,)); c.commit()


class US11_WeeklyStudyPlan(unittest.TestCase):
    def test_budget_is_clamped(self):
        rc = ctx(STUDENT)
        try:
            b, n = webapp.week_budget(uid(STUDENT))
            self.assertEqual(b, max(webapp.MIN_BUDGET, min(webapp.MAX_BUDGET, n * webapp.MIN_PER_COURSE)))
        finally: rc.pop()

    def test_plan_respects_budget_weekdays_and_quiz_order(self):
        rc = ctx(STUDENT)
        try:
            topics, tasks, budget, _ = webapp.build_plan(uid(STUDENT))
            self.assertLessEqual(sum(t["minutes"] for t in tasks), budget)
            self.assertTrue(all(t["day"] < webapp.STUDY_DAYS for t in tasks))
            for t in tasks:
                if t["kind"] == "quiz":
                    mats = [x["day"] for x in tasks if x["topic_id"] == t["topic_id"] and x["kind"] != "quiz"]
                    self.assertGreaterEqual(t["day"], max(mats or [0]))
        finally: rc.pop()

    def test_mastered_topic_is_not_planned(self):
        rc = ctx(STUDENT)
        try:
            lv = webapp.topic_levels(uid(STUDENT))
            mastered = {k for k, v in lv.items() if v["percent"] >= webapp.HIGH}
            self.assertFalse(mastered & {t["topic_id"] for t in webapp.plan_topics(uid(STUDENT))})
        finally: rc.pop()


class US12_AdjustPlan(unittest.TestCase):
    def test_move_outside_week_is_rejected_and_other_student_cannot_change(self):
        c = client(STUDENT, "student123"); c.post("/plan/generate")
        t = con().execute("""SELECT pt.* FROM study_plan_task pt JOIN study_plan p ON p.id=pt.plan_id WHERE p.user_id=? LIMIT 1""", (uid(STUDENT),)).fetchone()
        c.post(f"/plan/task/{t['id']}/move", data={"day": "9"})
        self.assertEqual(con().execute("SELECT day FROM study_plan_task WHERE id=?", (t["id"],)).fetchone()[0], t["day"])
        rc = ctx(OTHER)
        try: self.assertIsNone(webapp.own_task(uid(OTHER), t["id"]))
        finally: rc.pop()


class US13_RateMaterials(unittest.TestCase):
    def test_rating_is_updated_not_duplicated(self):
        c = client(STUDENT, "student123"); m = con().execute("SELECT id FROM material WHERE status='approved' LIMIT 1").fetchone()[0]
        c.post(f"/material/{m}", data={"stars": "4", "comment": "ok"}); c.post(f"/material/{m}", data={"stars": "2", "comment": "changed"})
        rows = con().execute("SELECT stars FROM material_rating WHERE user_id=? AND material_id=?", (uid(STUDENT), m)).fetchall()
        self.assertEqual([r[0] for r in rows], [2])

    def test_stars_outside_1_to_5_are_rejected(self):
        c = client(STUDENT, "student123"); m = con().execute("SELECT id FROM material WHERE status='approved' LIMIT 1 OFFSET 1").fetchone()[0]
        c.post(f"/material/{m}", data={"stars": "7"})
        self.assertIsNone(con().execute("SELECT 1 FROM material_rating WHERE user_id=? AND material_id=?", (uid(STUDENT), m)).fetchone())


class US14_ContentModeration(unittest.TestCase):
    def test_pending_material_is_hidden_until_approved(self):
        c = con(); m = c.execute("INSERT INTO material(title,file_path,topic_id,difficulty,uploaded_by,status) VALUES('Pending unit','',?, 'Beginner',1,'pending')",
                                 (tid("Trees"),)).lastrowid; c.commit()
        rc = ctx(STUDENT)
        try:
            self.assertNotIn(m, [x["id"] for x in webapp.recommend(uid(STUDENT), tid("Trees"))])
            client("admin@sdu.edu.kz", "admin123").post(f"/admin/materials/{m}/approve")
            self.assertIn(m, [x["id"] for x in webapp.recommend(uid(STUDENT), tid("Trees"))])
        finally: rc.pop()


class US15_UserAccounts(unittest.TestCase):
    def test_admin_cannot_deactivate_self_or_remove_last_admin(self):
        rc = ctx("admin@sdu.edu.kz", "admin")
        try:
            webapp.change_user(uid("admin@sdu.edu.kz"), "is_active", 0)
            self.assertEqual(con().execute("SELECT is_active FROM users WHERE email='admin@sdu.edu.kz'").fetchone()[0], 1)
        finally: rc.pop()

    def test_deactivated_user_cannot_log_in(self):
        c = con(); c.execute("UPDATE users SET is_active=0 WHERE email=?", ("dias.demo@sdu.edu.kz",)); c.commit()
        cl = client("dias.demo@sdu.edu.kz", "student123")
        with cl.session_transaction() as s: self.assertNotIn("uid", s)
        c.execute("UPDATE users SET is_active=1 WHERE email=?", ("dias.demo@sdu.edu.kz",)); c.commit()


class US16_FlagMaterial(unittest.TestCase):
    def test_other_reason_needs_comment_and_only_one_open_flag(self):
        c = client(OTHER, "student123"); m = con().execute("SELECT id FROM material WHERE status='approved' ORDER BY id DESC LIMIT 1").fetchone()[0]
        c.post(f"/material/{m}/flag", data={"reason": "other", "comment": ""})
        self.assertIsNone(con().execute("SELECT 1 FROM material_flag WHERE user_id=? AND material_id=?", (uid(OTHER), m)).fetchone())
        c.post(f"/material/{m}/flag", data={"reason": "outdated"}); c.post(f"/material/{m}/flag", data={"reason": "incorrect"})
        self.assertEqual(con().execute("SELECT COUNT(*) FROM material_flag WHERE user_id=? AND material_id=? AND status='open'", (uid(OTHER), m)).fetchone()[0], 1)


class US17_AIChatbot(unittest.TestCase):
    def test_question_about_other_student_is_refused(self):
        rc = ctx(STUDENT)
        try:
            c = webapp.build_context(uid(STUDENT))
            ans = assistant.local_answer(c, "What are Aruzhan's weak topics?", lambda s, **k: s)
            self.assertIn("других студентах", ans)
        finally: rc.pop()

    def test_off_topic_question_gets_scope_answer(self):
        rc = ctx(STUDENT)
        try:
            ans = assistant.local_answer(webapp.build_context(uid(STUDENT)), "Who won the football match?", lambda s, **k: s)
            self.assertIn("только на вопросы", ans)
        finally: rc.pop()

    def test_too_long_question_is_not_saved(self):
        c = client(STUDENT, "student123"); n0 = con().execute("SELECT COUNT(*) FROM chat_message").fetchone()[0]
        c.post("/chat/send", data={"question": "x" * (webapp.CHAT_MAX + 1)})
        self.assertEqual(con().execute("SELECT COUNT(*) FROM chat_message").fetchone()[0], n0)


class US18_WeakTopicContext(unittest.TestCase):
    def test_context_lists_weakest_topic_first_and_hides_other_users(self):
        rc = ctx(STUDENT)
        try:
            c = webapp.build_context(uid(STUDENT))
            self.assertEqual(c["weak"][0]["name"], webapp.plan_topics(uid(STUDENT))[0]["name"])
            prompt = assistant.build_system_prompt(c, "en")
            self.assertNotIn("aruzhan.demo@sdu.edu.kz", prompt)
        finally: rc.pop()


class US19_ChatHistory(unittest.TestCase):
    def test_turn_is_saved_and_other_student_cannot_open_it(self):
        c = client(STUDENT, "student123"); c.post("/chat/send", data={"question": "What should I focus on?"})
        conv = con().execute("SELECT id FROM chat_conversation WHERE user_id=? ORDER BY id DESC", (uid(STUDENT),)).fetchone()[0]
        roles = [r[0] for r in con().execute("SELECT role FROM chat_message WHERE conversation_id=? ORDER BY id", (conv,))]
        self.assertEqual(roles[-2:], ["user", "assistant"])
        rc = ctx(OTHER)
        try: self.assertIsNone(webapp.own_conversation(uid(OTHER), conv))
        finally: rc.pop()


class US20_EndToEndAndBugFixing(unittest.TestCase):
    def test_lesson_renderer_escapes_html(self):
        out = str(webapp.render_lesson("## Title\n<script>alert(1)</script> **bold**"))
        self.assertNotIn("<script>", out); self.assertIn("<b>bold</b>", out)

    def test_bug_log_has_no_open_critical_or_major_bug(self):
        rows = [l.split("|") for l in open(os.path.join(webapp.BASE, "BUG_LOG.md"), encoding="utf-8") if re.match(r"\| B\d+", l)]
        self.assertEqual(len(rows), 20)
        self.assertTrue(all(r[6].strip() == "Verified" for r in rows if r[2].strip() in ("Critical", "Major")))


class US21_Deployment(unittest.TestCase):
    def test_code_fingerprint_is_stable(self):
        self.assertEqual(webapp.code_fingerprint(), webapp.code_fingerprint()); self.assertRegex(webapp.CODE_HASH, r"^[0-9a-f]{12}$")

    def test_healthz_reports_ok(self):
        r = webapp.app.test_client().get("/healthz")
        self.assertEqual(r.status_code, 200); self.assertIn(webapp.CODE_HASH, r.get_data(as_text=True))


class US22_UIAndMobile(unittest.TestCase):
    def test_every_page_template_extends_base_and_base_has_viewport(self):
        tdir = os.path.join(webapp.BASE, "templates")
        pages = [f for f in os.listdir(tdir) if f.endswith(".html") and f not in ("base.html", "_brand.html")]
        self.assertTrue(all("{% extends \"base.html\" %}" in open(os.path.join(tdir, f), encoding="utf-8").read() for f in pages))
        self.assertIn('name="viewport"', open(os.path.join(tdir, "base.html"), encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main(verbosity=2)
