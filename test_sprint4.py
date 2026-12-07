"""Sprint 4 checks for US11, US12 and US13 (Given / When / Then from the QA sheets). Runs on a COPY of app.db.
Usage:  python test_sprint4.py
"""
import os, shutil, sqlite3, tempfile, time, re
import app as webapp
webapp.DEFAULT_LANG = "ru"   # these checks read the Russian interface texts (the platform itself starts in English)
for _k in ("GROQ_API_KEY", "ANTHROPIC_API_KEY"): os.environ.pop(_k, None)   # a real key from .env must not be used by the tests
import seed_sprint4_demo as seed

tmp = tempfile.mkdtemp(); shutil.copy(webapp.DB, os.path.join(tmp, "app.db"))
webapp.DB = os.path.join(tmp, "app.db"); webapp.app.config["TESTING"] = True
seed.webapp.DB = webapp.DB; seed.main()
results = []

def check(name, ok):
    results.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name)

def login(email, pw="student123"):
    c = webapp.app.test_client(); c.post("/login", data={"email": email, "password": pw}); return c

def db():
    con = sqlite3.connect(webapp.DB); con.row_factory = sqlite3.Row; return con

def uid(email): return db().execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()[0]

# ---------------- US11 ----------------
c = login("student.demo@sdu.edu.kz"); me = uid("student.demo@sdu.edu.kz")
t0 = time.perf_counter(); r = c.post("/plan/generate", follow_redirects=True); dt = time.perf_counter() - t0
html = r.get_data(as_text=True)
con = db()
plan = con.execute("SELECT * FROM study_plan WHERE user_id=?", (me,)).fetchone()
tasks = con.execute("SELECT pt.*, t.name FROM study_plan_task pt JOIN topic t ON t.id=pt.topic_id WHERE plan_id=? ORDER BY day, position", (plan["id"],)).fetchall()
check("US11 Given weak topic + goal, When student requests a plan, Then a plan with tasks is created", plan and len(tasks) > 0)
first_day = [t["name"] for t in tasks if t["day"] == 0]
check("US11 Weakest topic (Recursion, 25%) is scheduled first on Monday", tasks[0]["name"] == "Recursion" and "Recursion" in first_day)
check("US11 Mastered topic (SQL Joins, latest quiz 100%) is NOT in the plan", all(t["name"] != "SQL Joins" for t in tasks))
total = sum(t["minutes"] for t in tasks)
check(f"US11 Workload stays within the weekly limit ({total} <= {plan['budget_min']} min for 2 active courses)", total <= plan["budget_min"] == 240)
check("US11 No tasks on Saturday/Sunday (kept as buffer)", all(t["day"] < 5 for t in tasks))
quiz_ok = all(t["day"] >= max([x["day"] for x in tasks if x["topic_id"] == t["topic_id"] and x["kind"] == "material"] or [0])
              for t in tasks if t["kind"] == "quiz")
check("US11 A topic's quiz is never scheduled before its materials", quiz_ok)
check(f"US11 (Deferred) Plan generation is under 5 seconds ({dt*1000:.0f} ms)", dt < 5)
c.post("/plan/generate"); n_plans = db().execute("SELECT COUNT(*) FROM study_plan WHERE user_id=?", (me,)).fetchone()[0]
check("US11 Regenerating replaces this week's plan (still 1 plan)", n_plans == 1)

# real time: a new quiz result makes the plan stale
qz = db().execute("SELECT id FROM quiz WHERE topic_id=(SELECT id FROM topic WHERE name='Recursion')").fetchone()[0]
c.get(f"/quiz/{qz}");
with c.session_transaction() as s: tok = s[f"qt_{qz}"]
qs = db().execute("SELECT id, correct FROM quiz_question WHERE quiz_id=?", (qz,)).fetchall()
time.sleep(1.1)
c.post(f"/quiz/{qz}", data={"token": tok, **{f"ans_{x['id']}": x["correct"] for x in qs}})
check("US11 After a new quiz result the plan page asks to refresh", "появились новые результаты" in c.get("/plan").get_data(as_text=True))
c.post("/plan/generate"); names = {r[0] for r in db().execute("SELECT t.name FROM study_plan_task pt JOIN topic t ON t.id=pt.topic_id JOIN study_plan p ON p.id=pt.plan_id WHERE p.user_id=?", (me,))}
check("US11 After 100% on Recursion, the refreshed plan drops Recursion", "Recursion" not in names and names)

# scenario 2: no quiz yet
c2 = webapp.app.test_client()
c2.post("/register", data={"full_name": "New Student", "email": "new.qa@sdu.edu.kz", "password": "pass1"})
c2.post("/login", data={"email": "new.qa@sdu.edu.kz", "password": "pass1"})
c2.post("/profile", data={"full_name": "New Student", "email": "new.qa@sdu.edu.kz", "learning_goals": "x", "courses": ["1"], "topics": ["1"]})
page = c2.get("/plan").get_data(as_text=True)
r = c2.post("/plan/generate", follow_redirects=True).get_data(as_text=True)
check("US11 Given no quiz taken, Then the page asks to complete a quiz first and no plan is saved",
      "Сначала пройдите квиз" in page and "пройдите хотя бы один квиз" in r and
      not db().execute("SELECT 1 FROM study_plan WHERE user_id=?", (uid("new.qa@sdu.edu.kz"),)).fetchone())

# ---------------- US12 ----------------
import re
def day_html(html, d):
    m = re.search(rf'data-day="{d}">(.*?)(?=data-day="{d+1}"|<form id="moveform")', html, re.S); return m.group(1) if m else ""
def task(tid): return db().execute("SELECT * FROM study_plan_task WHERE id=?", (tid,)).fetchone()
pid = db().execute("SELECT id FROM study_plan WHERE user_id=?", (me,)).fetchone()[0]
t1 = db().execute("SELECT * FROM study_plan_task WHERE plan_id=? AND day=0 ORDER BY position", (pid,)).fetchone()
r = c.post(f"/plan/task/{t1['id']}/move", data={"day": "2"}, follow_redirects=True).get_data(as_text=True)
check("US12 Given an open plan, When a task is moved Monday -> Wednesday, Then the new day is saved and shown",
      task(t1["id"])["day"] == 2 and "перенесена: Пн → Ср" in r and t1["title"] in day_html(r, 2) and t1["title"] not in day_html(r, 0))
fresh = login("student.demo@sdu.edu.kz").get("/plan").get_data(as_text=True)
check("US12 The change is still there the next time the plan is opened (new session)", t1["title"] in day_html(fresh, 2))
for bad_day in ("7", "-1", "abc"):
    c.post(f"/plan/task/{t1['id']}/move", data={"day": bad_day})
r = c.post(f"/plan/task/{t1['id']}/move", data={"day": "9"}, follow_redirects=True).get_data(as_text=True)
check("US12 A task cannot be moved outside the current week (days 7, -1, 9, text are rejected)",
      task(t1["id"])["day"] == 2 and "за пределы текущей недели" in r)
r = c.post(f"/plan/task/{t1['id']}/move", data={"day": "5"}, follow_redirects=True).get_data(as_text=True)
check("US12 A task can be moved to the weekend buffer (Saturday)", task(t1["id"])["day"] == 5 and t1["title"] in day_html(r, 5))
t2 = db().execute("SELECT * FROM study_plan_task WHERE plan_id=? AND status='pending' AND id!=? ORDER BY day, position", (pid, t1["id"])).fetchone()
r = c.post(f"/plan/task/{t2['id']}/skip", follow_redirects=True).get_data(as_text=True)
check("US12 Given a pending task, When it is marked Skip, Then it is skipped and removed from the day's list",
      task(t2["id"])["status"] == "skipped" and t2["title"] not in day_html(r, t2["day"]) and "Пропущенные задачи" in r)
r = c.post(f"/plan/task/{t2['id']}/restore", follow_redirects=True).get_data(as_text=True)
check("US12 A skipped task can be returned to the plan", task(t2["id"])["status"] == "pending" and t2["title"] in day_html(r, t2["day"]))
other = login("aruzhan.demo@sdu.edu.kz")
other.post(f"/plan/task/{t2['id']}/skip"); other.post(f"/plan/task/{t2['id']}/move", data={"day": "4"})
check("US12 Another student cannot change my plan", task(t2["id"])["status"] == "pending" and task(t2["id"])["day"] == t2["day"])
t0 = time.perf_counter(); c.post(f"/plan/task/{t2['id']}/move", data={"day": "3"}); c.get("/plan"); dt = time.perf_counter() - t0
check(f"US12 (Deferred) Change + reload of the plan under 5 seconds ({dt*1000:.0f} ms)", dt < 5 and task(t2["id"])["day"] == 3)

# ---------------- US13 ----------------
mid = db().execute("SELECT id FROM material WHERE title='Sorting Algorithms'").fetchone()[0]
r = c.post(f"/material/{mid}", data={"stars": "4", "comment": "Helpful animations"}, follow_redirects=True).get_data(as_text=True)
row = db().execute("SELECT * FROM material_rating WHERE user_id=? AND material_id=?", (me, mid)).fetchone()
check("US13 Given an opened material, When stars + comment are submitted, Then rating is saved with confirmation",
      row and row["stars"] == 4 and row["comment"] == "Helpful animations" and "Оценка сохранена" in r)
check("US13 Rating is linked to the correct material and student", row["material_id"] == mid and row["user_id"] == me)
r = c.post(f"/material/{mid}", data={"stars": "2", "comment": "Changed my mind"}, follow_redirects=True).get_data(as_text=True)
cnt = db().execute("SELECT COUNT(*), MAX(stars) FROM material_rating WHERE user_id=? AND material_id=?", (me, mid)).fetchone()
check("US13 Given an existing rating, When changed and resubmitted, Then it is updated, not duplicated",
      cnt[0] == 1 and cnt[1] == 2 and "Оценка обновлена" in r)
con = db()
try:
    con.execute("INSERT INTO material_rating VALUES(?,?,?,?,?,?)", (me, mid, 5, "", "x", "x")); con.commit(); dup = True
except sqlite3.IntegrityError: dup = False
finally: con.close()
check("US13 The database itself rejects a duplicate (student, material) pair", not dup)
bad = c.post(f"/material/{mid}", data={"stars": "7", "comment": ""}, follow_redirects=True).get_data(as_text=True)
long = c.post(f"/material/{mid}", data={"stars": "3", "comment": "x" * 301}, follow_redirects=True).get_data(as_text=True)
check("US13 Invalid stars / too long comment are rejected, rating unchanged",
      "от 1 до 5" in bad and "слишком длинный" in long and db().execute("SELECT stars FROM material_rating WHERE user_id=? AND material_id=?", (me, mid)).fetchone()[0] == 2)
# ranking: materials at the same level distance are reordered by rating
with webapp.app.app_context():
    webapp.g.db = sqlite3.connect(webapp.DB); webapp.g.db.row_factory = sqlite3.Row
    # two new Beginner Recursion materials: the one that gets 5 stars must go above the one with 1 star
    d = webapp.g.db
    a = d.execute("INSERT INTO material(title,file_path,topic_id,difficulty,uploaded_by) VALUES('Recursion A','',1,'Beginner',1)").lastrowid
    b = d.execute("INSERT INTO material(title,file_path,topic_id,difficulty,uploaded_by) VALUES('Recursion B','',1,'Beginner',1)").lastrowid
    d.commit()
    order1 = [m["title"] for m in webapp.recommend(me) if m["title"] in ("Recursion A", "Recursion B")]
    d.execute("INSERT INTO material_rating VALUES(?,?,1,'','x','x')", (me, a)); d.execute("INSERT INTO material_rating VALUES(?,?,5,'','x','x')", (me, b)); d.commit()
    order2 = [m["title"] for m in webapp.recommend(me) if m["title"] in ("Recursion A", "Recursion B")]
check(f"US13 Ratings feed the recommendation ranking in real time ({order1} -> {order2})", order1 == ["Recursion A", "Recursion B"] and order2 == ["Recursion B", "Recursion A"])

# ---------------- shared ----------------
inst = login("teacher@sdu.edu.kz", "teacher123")
check("Shared: instructors cannot open the study plan or rate materials",
      inst.get("/plan").status_code == 302 and inst.post(f"/material/{mid}", data={"stars": "5"}).status_code == 302)
check("Shared: instructor material list shows the average rating", "★" in inst.get("/instructor").get_data(as_text=True))
# database failure while saving -> warning, nothing saved
orig = webapp.db
class Broken:
    def __init__(s, real): s.real = real
    def execute(s, sql, *a):
        if sql.lstrip().upper().startswith(("INSERT", "DELETE", "UPDATE")): raise sqlite3.OperationalError("disk I/O error")
        return s.real.execute(sql, *a)
    def __getattr__(s, k): return getattr(s.real, k)
webapp.db = lambda: Broken(orig())
r1 = c.post(f"/material/{mid}", data={"stars": "5", "comment": "lost"}, follow_redirects=True).get_data(as_text=True)
r2 = c.post("/plan/generate", follow_redirects=True).get_data(as_text=True)
r3 = c.post(f"/plan/task/{t2['id']}/move", data={"day": "1"}, follow_redirects=True).get_data(as_text=True)
webapp.db = orig
ok1 = "Оценка не сохранена" in r1 and db().execute("SELECT stars FROM material_rating WHERE user_id=? AND material_id=?", (me, mid)).fetchone()[0] == 2
check("Shared: DB failure shows a warning and keeps old data (rating, plan, task move)", ok1 and "План не создан" in r2
      and "Изменение не сохранено" in r3 and task(t2["id"])["day"] == 3
      and db().execute("SELECT COUNT(*) FROM study_plan WHERE user_id=?", (me,)).fetchone()[0] == 1)

print(f"\n{sum(ok for _, ok in results)} of {len(results)} checks pass")
shutil.rmtree(tmp)
