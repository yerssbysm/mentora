"""Sprint 5 checks for US14, US15 and US16 (Given / When / Then from the QA sheets). Runs on a COPY of app.db.
Usage:  python test_sprint5.py
"""
import os, shutil, sqlite3, tempfile, time
import app as webapp
webapp.DEFAULT_LANG = "ru"   # these checks read the Russian interface texts (the platform itself starts in English)
for _k in ("GROQ_API_KEY", "ANTHROPIC_API_KEY"): os.environ.pop(_k, None)   # a real key from .env must not be used by the tests
import seed_sprint5_demo as seed

tmp = tempfile.mkdtemp(); shutil.copy(webapp.DB, os.path.join(tmp, "app.db"))
webapp.DB = os.path.join(tmp, "app.db"); webapp.app.config["TESTING"] = True
seed.webapp.DB = webapp.DB; seed.main()
results = []

def check(name, ok):
    results.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name)

def login(email, pw="student123"):
    c = webapp.app.test_client(); r = c.post("/login", data={"email": email, "password": pw}, follow_redirects=True); c.last = r.get_data(as_text=True); return c

def db():
    con = sqlite3.connect(webapp.DB); con.row_factory = sqlite3.Row; return con

def one(sql, *a): return db().execute(sql, a).fetchone()
def uid(email): return one("SELECT id FROM users WHERE email=?", email)[0]
def mid(title): return one("SELECT id FROM material WHERE title=?", title)[0]
def recs(user):
    with webapp.app.app_context(): return [m["title"] for m in webapp.recommend(user)]
def text(r): return r.get_data(as_text=True)

admin = login("admin@sdu.edu.kz", "admin123"); me_admin = uid("admin@sdu.edu.kz")
student = login("student.demo@sdu.edu.kz"); me = uid("student.demo@sdu.edu.kz")
teacher = login("teacher@sdu.edu.kz", "teacher123")

# ---------------- US14 ----------------
anon = webapp.app.test_client()
check("US14 Non-admin users cannot open the content dashboard (student, instructor, not logged in)",
      student.get("/admin/materials").status_code == 302 and teacher.get("/admin/materials").status_code == 302
      and "/login" in anon.get("/admin/materials").headers["Location"]
      and student.post(f"/admin/materials/{mid('Recursion Basics')}/remove").status_code == 302
      and one("SELECT status FROM material WHERE title='Recursion Basics'")[0] == "approved")
t0 = time.perf_counter(); page = text(admin.get("/admin/materials")); dt = time.perf_counter() - t0
rows = db().execute("SELECT title, status FROM material").fetchall()
check(f"US14 Every material in the table is shown on the dashboard with its status ({len(rows)} materials)",
      all(r["title"] in page for r in rows) and f"На проверке ({sum(r['status']=='pending' for r in rows)})" in page)
check(f"US14 (Deferred) Dashboard loads under 5 seconds ({dt*1000:.0f} ms)", dt < 5)
teacher.post("/instructor", data={"title": "Recursion Visual Guide", "topic_id": "1", "difficulty": "Beginner"})
new = mid("Recursion Visual Guide")
check("US14 A new instructor upload is saved as pending and NOT recommended yet",
      one("SELECT status FROM material WHERE id=?", new)[0] == "pending" and "Recursion Visual Guide" not in recs(me)
      and student.get(f"/material/{new}").status_code == 302)
n0 = one("SELECT COUNT(*) FROM notification WHERE material_id=?", new)[0]
r = text(admin.post(f"/admin/materials/{new}/approve", headers={"Referer": "/admin/materials"}, follow_redirects=True))
check("US14 Given a pending material, When the admin approves it, Then it becomes visible in student recommendations",
      one("SELECT status, reviewed_by FROM material WHERE id=?", new)["status"] == "approved" and "Recursion Visual Guide" in recs(me) and "одобрен" in r)
check("US14 Approval sends the US9 notification to students with this difficult topic",
      n0 == 0 and one("SELECT COUNT(*) FROM notification WHERE material_id=? AND user_id=?", new, me)[0] == 1)
student.post("/plan/generate")
r = text(admin.post(f"/admin/materials/{new}/remove", follow_redirects=True))
check("US14 Given an approved material, When the admin removes it, Then it no longer appears in any recommendations",
      one("SELECT status FROM material WHERE id=?", new)[0] == "removed"
      and all("Recursion Visual Guide" not in recs(u[0]) for u in db().execute("SELECT id FROM users WHERE role='student'")))
student.post("/plan/generate")
check("US14 A removed material is gone from the dashboard, the material page and new study plans",
      "Recursion Visual Guide" not in text(student.get("/dashboard")) and student.get(f"/material/{new}").status_code == 302
      and not one("SELECT 1 FROM study_plan_task WHERE material_id=?", new))

# ---------------- US16 ----------------
bt = mid("Tree Traversal")
r = text(student.post(f"/material/{bt}/flag", data={"reason": "outdated", "comment": "Uses an old Python 2 syntax"}, follow_redirects=True))
f = one("SELECT * FROM material_flag WHERE user_id=? AND material_id=?", me, bt)
check("US16 Given a recommended material, When the student reports it with a reason, Then the flag is saved",
      f and f["reason"] == "outdated" and f["status"] == "open" and "Жалоба отправлена" in r)
q_page = text(admin.get("/admin/materials"))
check("US16 The flagged material appears in the admin review queue at once, with the reason and comment",
      "Tree Traversal" in q_page.split("Все материалы")[0] and "Uses an old Python 2 syntax" in q_page)
r = text(student.post(f"/material/{bt}/flag", data={"reason": "incorrect", "comment": "again"}, follow_redirects=True))
check("US16 Given an existing flag, When the student flags the same material again, Then a message says it is already flagged",
      "уже сообщили" in r and one("SELECT COUNT(*) FROM material_flag WHERE user_id=? AND material_id=?", me, bt)[0] == 1)
con = db()
try: con.execute("INSERT INTO material_flag(user_id,material_id,reason,status) VALUES(?,?,'other','open')", (me, bt)); con.commit(); dup = True
except sqlite3.IntegrityError: dup = False
finally: con.close()
check("US16 The database itself allows only one open flag per student and material", not dup)
mt = mid("Sorting Algorithms")
r1 = text(student.post(f"/material/{mt}/flag", data={"reason": ""}, follow_redirects=True))
r2 = text(student.post(f"/material/{mt}/flag", data={"reason": "other", "comment": ""}, follow_redirects=True))
check("US16 A flag without a reason (or 'Other' without a comment) is rejected",
      "Выберите причину" in r1 and "опишите проблему" in r2 and not one("SELECT 1 FROM material_flag WHERE material_id=? AND user_id=?", mt, me))
check("US16 Instructors and admins cannot submit a student flag",
      teacher.post(f"/material/{mt}/flag", data={"reason": "outdated"}).status_code == 302 and not one("SELECT 1 FROM material_flag WHERE material_id=?", mt))
admin.post(f"/admin/flags/{bt}/dismiss")
check("US16 Admin marks the material as fine: flags are closed, material stays recommended, student may report again later",
      one("SELECT status FROM material_flag WHERE user_id=? AND material_id=?", me, bt)[0] == "dismissed" and "Tree Traversal" in recs(me)
      and "Сообщить: устарел" in text(student.get(f"/material/{bt}")))
bi = mid("Binary Trees Intro")
admin.post(f"/admin/materials/{bi}/remove")
check("US16 Removing a flagged material resolves its flags and takes it out of recommendations",
      not one("SELECT 1 FROM material_flag WHERE material_id=? AND status='open'", bi)
      and one("SELECT COUNT(*) FROM material_flag WHERE material_id=? AND status='resolved'", bi)[0] == 2
      and all("Binary Trees Intro" not in recs(u[0]) for u in db().execute("SELECT id FROM users WHERE role='student'")))
t0 = time.perf_counter(); student.post(f"/material/{mt}/flag", data={"reason": "incorrect", "comment": "Wrong complexity for merge sort"}); dt = time.perf_counter() - t0
check(f"US16 (Deferred) Flag submission under 5 seconds ({dt*1000:.0f} ms)", dt < 5 and one("SELECT 1 FROM material_flag WHERE material_id=? AND user_id=?", mt, me))

# ---------------- US15 ----------------
t0 = time.perf_counter(); page = text(admin.get("/admin/users")); dt = time.perf_counter() - t0
users = db().execute("SELECT email, is_active FROM users").fetchall()
check(f"US15 The user list shows every account ({len(users)}) with its role and status",
      all(u["email"] in page for u in users) and page.count("Деактивирован</span>") == sum(not u["is_active"] for u in users))
check(f"US15 (Deferred) User list loads under 5 seconds ({dt*1000:.0f} ms)", dt < 5)
dias = login("dias.demo@sdu.edu.kz"); d_id = uid("dias.demo@sdu.edu.kz")
before = dias.get("/instructor").status_code
admin.post(f"/admin/users/{d_id}/role", data={"role": "instructor"})
r = dias.get("/instructor", follow_redirects=True)
check("US15 Admin changes a user's role and the new permissions apply on the user's next action (same session)",
      before == 302 and one("SELECT role FROM users WHERE id=?", d_id)[0] == "instructor" and "Панель преподавателя" in text(r)
      and dias.get("/plan").status_code == 302)
admin.post(f"/admin/users/{d_id}/role", data={"role": "student"})
admin.post(f"/admin/users/{d_id}/role", data={"role": "superuser"})
check("US15 An unknown role is rejected", one("SELECT role FROM users WHERE id=?", d_id)[0] == "student")
a_id = uid("aruzhan.demo@sdu.edu.kz"); aruzhan = login("aruzhan.demo@sdu.edu.kz")
admin.post(f"/admin/users/{a_id}/active", data={"active": "0"})
r1 = aruzhan.get("/dashboard", follow_redirects=True); again = login("aruzhan.demo@sdu.edu.kz")
check("US15 Given a student account, When the admin deactivates it, Then the user cannot log in (and an open session ends)",
      one("SELECT is_active FROM users WHERE id=?", a_id)[0] == 0 and "деактивирован" in text(r1)
      and "деактивирован" in again.last and again.get("/dashboard").status_code == 302)
admin.post(f"/admin/users/{a_id}/active", data={"active": "1"})
check("US15 A reactivated account can log in again", login("aruzhan.demo@sdu.edu.kz").get("/dashboard").status_code == 200)
r = text(admin.post(f"/admin/users/{me_admin}/active", data={"active": "0"}, follow_redirects=True))
r2 = text(admin.post(f"/admin/users/{me_admin}/role", data={"role": "student"}, follow_redirects=True))
check("US15 Given the admin's own row, When they try to deactivate it, Then an error is shown and nothing changes",
      "Нельзя деактивировать собственный аккаунт" in r and "Нельзя изменить собственную роль" in r2
      and tuple(one("SELECT is_active, role FROM users WHERE id=?", me_admin)) == (1, "admin"))
student.post(f"/admin/users/{a_id}/active", data={"active": "0"}); teacher.post(f"/admin/users/{a_id}/role", data={"role": "admin"})
check("US15 Non-admin users cannot change accounts", tuple(one("SELECT is_active, role FROM users WHERE id=?", a_id)) == (1, "student"))

# ---------------- shared: database failure ----------------
orig = webapp.db
class Broken:
    def __init__(s, real): s.real = real
    def execute(s, sql, *a):
        if sql.lstrip().upper().startswith(("INSERT", "DELETE", "UPDATE")): raise sqlite3.OperationalError("disk I/O error")
        return s.real.execute(sql, *a)
    def __getattr__(s, k): return getattr(s.real, k)
pend = mid("Quick Sort Step by Step"); so = mid("SQL JOIN Tutorial")
webapp.db = lambda: Broken(orig())
r1 = text(admin.post(f"/admin/materials/{pend}/approve", follow_redirects=True))
r2 = text(admin.post(f"/admin/users/{d_id}/active", data={"active": "0"}, follow_redirects=True))
r3 = text(student.post(f"/material/{so}/flag", data={"reason": "outdated"}, follow_redirects=True))
webapp.db = orig
check("Shared: DB failure shows a warning and changes nothing (approve, deactivate, flag)",
      "Статус не изменён" in r1 and "Изменение не сохранено" in r2 and "Жалоба не отправлена" in r3
      and one("SELECT status FROM material WHERE id=?", pend)[0] == "pending" and one("SELECT is_active FROM users WHERE id=?", d_id)[0] == 1
      and not one("SELECT 1 FROM material_flag WHERE material_id=? AND user_id=?", so, me))

print(f"\n{sum(ok for _, ok in results)} of {len(results)} checks pass")
shutil.rmtree(tmp)
