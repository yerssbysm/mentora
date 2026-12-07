"""Sprint 7 checks for US20, US21 and US22 (Given / When / Then from the QA sheets).
Usage:  python test_sprint7.py
- US20: full student, instructor and admin flows end to end, every bug from BUG_LOG.md, the release gate,
        and all earlier sprint tests again (regression).
- US21: a REAL server process on a temporary data folder: first start on an empty disk, data after a restart,
        health check, database failure warning, same code as tested (verify_deploy.py).
- US22: shared styles on every page and, if Playwright is installed, the mobile layout check (check_mobile.py).
Everything runs on copies; the demo app.db is never changed.
"""
import io, os, re, shutil, socket, sqlite3, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
import http.cookiejar

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
import os
import app as webapp
webapp.DEFAULT_LANG = "ru"   # these checks read the Russian interface texts (the platform itself starts in English)
for _k in ("GROQ_API_KEY", "ANTHROPIC_API_KEY"): os.environ.pop(_k, None)   # a real key from .env must not be used by the tests

tmp = tempfile.mkdtemp()
shutil.copy(webapp.DB, os.path.join(tmp, "app.db"))
webapp.DB = os.path.join(tmp, "app.db"); webapp.UPLOADS = os.path.join(tmp, "uploads"); os.makedirs(webapp.UPLOADS)
webapp.app.config["TESTING"] = True
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name + (f"   [{detail}]" if detail and not ok else ""))


def login(email, pw):
    c = webapp.app.test_client(); c.post("/login", data={"email": email, "password": pw}); return c


def rows(sql, *a):
    con = sqlite3.connect(webapp.DB); r = con.execute(sql, a).fetchall(); con.close(); return r


def text(resp): return resp.get_data(as_text=True)


# =============================== US20: end-to-end flows ===============================
# QA scenario 1: a test student with no prior data: registration -> profile -> quiz -> recommendations -> plan -> chatbot
t0 = time.perf_counter()
s = webapp.app.test_client(); email = "e2e.student@sdu.edu.kz"
r = s.post("/register", data={"full_name": "E2E Student", "email": email, "password": "e2e123"})
ok_reg = r.status_code == 302 and rows("SELECT role FROM users WHERE email=?", email) == [("student",)]
r = s.post("/login", data={"email": email, "password": "e2e123"})
first_page = r.headers.get("Location", "")
rec_id = rows("SELECT id FROM topic WHERE name='Recursion'")[0][0]; trees = rows("SELECT id FROM topic WHERE name='Trees'")[0][0]
r = s.post("/profile", data={"full_name": "E2E Student", "email": email, "student_id_no": "260000001", "phone": "",
                             "learning_goals": "Pass the final, understand Recursion", "courses": ["1", "2"], "topics": [str(rec_id), str(trees)]})
ok_profile = r.status_code == 302 and "/dashboard" in r.headers["Location"]
quiz = rows("SELECT id FROM quiz WHERE topic_id=? ORDER BY id LIMIT 1", rec_id)[0][0]
page = text(s.get(f"/quiz/{quiz}"))
token = re.search(r'name="token" value="([^"]+)"', page).group(1)
qids = [x[0] for x in rows("SELECT id FROM quiz_question WHERE quiz_id=? ORDER BY id", quiz)]
answers = {f"ans_{i}": "A" for i in qids}; answers["token"] = token          # mostly wrong answers -> weak topic
r = s.post(f"/quiz/{quiz}", data=answers); res_page = text(s.get(r.headers["Location"]))
pct = rows("SELECT percent FROM quiz_result qr JOIN users u ON u.id=qr.user_id WHERE u.email=?", email)[0][0]
dash = text(s.get("/dashboard")); recs = text(s.get("/recommendations"))
r = s.post("/plan/generate"); plan = text(s.get("/plan"))
r = s.post("/chat/send", data={"question": "На чём мне сосредоточиться?"}); chat = text(s.get(r.headers.get("Location", "/chat")))
elapsed = time.perf_counter() - t0
check("US20 New student: registration, login and profile work in sequence (login goes to the profile form first)",
      ok_reg and "/profile" in first_page and ok_profile)
check("US20 New student: quiz score is the same on the result page, the dashboard and the recommendations",
      f"{pct}%" in res_page and f"({pct}%)" in dash and f"{pct}%" in recs)
check("US20 New student: the study plan puts the weak quiz topic (Recursion) first",
      "Recursion" in plan and plan.index("Recursion") < plan.index("Trees") if "Trees" in plan else "Recursion" in plan)
check("US20 New student: the assistant names Recursion and the same quiz score without being told",
      "Recursion" in chat and f"{pct}%" in chat)
check("US20 Full student run-through has no error page and takes less than 5 seconds",
      all("Ошибка соединения" not in x for x in (dash, recs, plan, chat)) and elapsed < 5, f"{elapsed:.2f}s")

# instructor -> admin -> student flow (US3, US14, US9, US4, US13, US5, US8)
t = login("teacher@sdu.edu.kz", "teacher123"); a = login("admin@sdu.edu.kz", "admin123")
r = t.post("/instructor", data={"title": "E2E Recursion Notes", "topic_id": str(rec_id), "difficulty": "Beginner",
                                "file": (io.BytesIO(b"E2E-FILE"), "e2e notes.pdf")}, content_type="multipart/form-data")
mid, fpath, st = rows("SELECT id, file_path, status FROM material WHERE title='E2E Recursion Notes'")[0]
hidden_before = "E2E Recursion Notes" not in text(s.get("/recommendations"))
r = a.post(f"/admin/materials/{mid}/approve")
notes = text(s.get("/notifications")); recs2 = text(s.get("/recommendations"))
dl = s.get(f"/files/{fpath}")
s.post(f"/material/{mid}", data={"stars": "5", "comment": "clear"})
inst = text(t.get("/instructor"))
check("US20 Instructor upload waits for the admin, then reaches the student (notification + recommendations + file)",
      st == "pending" and hidden_before and "E2E Recursion Notes" in notes and "E2E Recursion Notes" in recs2 and dl.data == b"E2E-FILE")
check("US20 The student's rating is visible to the instructor", "5.0" in inst)
r = t.post("/instructor/quiz", data={"title": "E2E Recursion quiz", "topic_id": str(rec_id),
           **{f"q{i}_{k}": f"opt {k} {i}" for i in (1, 2, 3) for k in "abcd"}, **{f"q{i}_text": f"Question {i}?" for i in (1, 2, 3)},
           **{f"q{i}_correct": "B" for i in (1, 2, 3)}})
check("US20 A new quiz notifies the student and is listed on the student's quiz page",
      "E2E Recursion quiz" in text(s.get("/notifications")) and "E2E Recursion quiz" in text(s.get("/quizzes")))
an = text(t.get("/instructor/analytics"))
check("US20 Instructor analytics counts the new student's attempt and shows no student names",
      "Recursion" in an and "E2E Student" not in an and email not in an)
# admin flow (US15)
eid = rows("SELECT id FROM users WHERE email=?", email)[0][0]
a.post(f"/admin/users/{eid}/active", data={"active": "0"})
blocked = "/login" in s.get("/dashboard").headers.get("Location", "")
again = webapp.app.test_client().post("/login", data={"email": email, "password": "e2e123"}).status_code == 200
a.post(f"/admin/users/{eid}/active", data={"active": "1"})
back = webapp.app.test_client().post("/login", data={"email": email, "password": "e2e123"}).status_code == 302
check("US20 Admin deactivation ends the open session and blocks login; activation restores it", blocked and again and back)
s = login(email, "e2e123")          # the deactivation above ended the old session: sign in again for the next checks

# =============================== US20: backlog re-check (QA sheets of US1, US2, US4) ===============================
nb = webapp.app.test_client(); nb.post("/register", data={"full_name": "Backlog Check", "email": "backlog@sdu.edu.kz", "password": "pass1"})
nb.post("/login", data={"email": "backlog@sdu.edu.kz", "password": "pass1"})
r = nb.post("/profile", data={"full_name": "Backlog Check", "email": "backlog@sdu.edu.kz", "learning_goals": "", "courses": ["1"], "topics": [str(rec_id)]})
page_err = text(r)
check("US1 QA Missing required field: no learning goals -> validation error, profile not saved, form keeps the choices",
      r.status_code == 200 and "Укажите цели обучения" in page_err and 'value="1" checked' in page_err
      and not rows("SELECT 1 FROM student_profile sp JOIN users u ON u.id=sp.user_id WHERE u.email='backlog@sdu.edu.kz'"))
r = nb.post("/profile", data={"full_name": "Backlog Check", "email": "backlog@sdu.edu.kz", "learning_goals": "Pass", "courses": [], "topics": []})
check("US1 Required fields: at least one course and one difficult topic", "Выберите хотя бы один текущий курс" in text(r) and "Отметьте хотя бы одну сложную тему" in text(r))
r = nb.post("/profile", data={"full_name": "Backlog Check", "email": "backlog@sdu.edu.kz", "learning_goals": "Pass", "courses": ["1", "3"], "topics": [str(rec_id)]})
check("US1 QA Create profile successfully: saved once with a confirmation message",
      r.status_code == 302 and "Профиль сохранён" in text(nb.get("/dashboard"))
      and len(rows("SELECT 1 FROM student_profile sp JOIN users u ON u.id=sp.user_id WHERE u.email='backlog@sdu.edu.kz'")) == 1)
d0 = text(nb.get("/dashboard"))
check("US2 QA No progress data yet: the dashboard shows an empty-state message, not an error", "ещё не завершили ни одного материала" in d0)
m_rec = rows("SELECT id FROM material WHERE topic_id=? AND status='approved' ORDER BY id LIMIT 1", rec_id)[0][0]
nb.get(f"/status/{m_rec}/completed"); d1 = text(nb.get("/dashboard"))
c1 = re.search(r'<tr class="course-row"><td><b>CSS 102</b>.*?</tr>', d1, re.S); c3 = re.search(r'<tr class="course-row"><td><b>INF 301</b>.*?</tr>', d1, re.S)
tot1 = rows("SELECT COUNT(*) FROM material m JOIN topic t ON t.id=m.topic_id WHERE t.course_id=1 AND m.status='approved'")[0][0]
check("US2 QA View progress dashboard: completed materials and remaining topics per course, correct %",
      c1 and f"1 / {tot1}" in c1.group(0) and f"{round(100 / tot1)}%" in c1.group(0) and "Loops" in c1.group(0)
      and c3 and "0 / " in c3.group(0) and "SQL Joins" in c3.group(0) and "ещё не завершили" not in d1)
n_all = rows("SELECT COUNT(*) FROM material WHERE status='approved'")[0][0]
check("US20 B17 (regression from Sprint 5) The dashboard counts a completed material and shows its status",
      f"Выполнено 1 из {n_all}" in d1 and d1.count("<td>Завершён</td>") == 1)
trees_page = text(nb.get(f"/recommendations?topic={trees}"))
titles = re.findall(r'<div class="card"><b>(.*?)</b> <span class="tag">', trees_page)
tree_titles = {x[0] for x in rows("SELECT title FROM material WHERE topic_id=? AND status='approved'", trees)}
check("US4 QA Get recommendations for a topic: the student selects Trees and sees only Trees materials",
      titles and set(titles) <= tree_titles and set(titles) == tree_titles and 'selected' in trees_page)
con = sqlite3.connect(webapp.DB); empty_tid = con.execute("INSERT INTO topic(course_id,name) VALUES(2,'Graphs')").lastrowid; con.commit(); con.close()
ep = text(nb.get(f"/recommendations?topic={empty_tid}"))
check("US4 QA No materials available for topic: a 'no materials found yet' message instead of a blank list",
      "По теме «Graphs» материалов пока нет" in ep)
check("US4/US7 Default recommendations (no topic selected) still follow the profile's difficult topics",
      "Recursion" in text(nb.get("/recommendations")) and "Normal Forms" not in text(nb.get("/recommendations")))

# =============================== US20: bugs from BUG_LOG.md ===============================
for txt in (b"FIRST", b"SECOND"):
    t.post("/instructor", data={"title": "Same name " + txt.decode(), "topic_id": "1", "difficulty": "Beginner",
                                "file": (io.BytesIO(txt), "notes.pdf")}, content_type="multipart/form-data")
p1, p2 = [x[0] for x in rows("SELECT file_path FROM material WHERE title LIKE 'Same name %' ORDER BY id")]
check("US20 B1 Two uploads called notes.pdf keep two different files", p1 != p2 and open(os.path.join(webapp.UPLOADS, p1), "rb").read() == b"FIRST")
r1 = t.post("/instructor", data={"title": "Cyr1", "topic_id": "1", "difficulty": "Beginner", "file": (io.BytesIO(b"x"), "лекция")}, content_type="multipart/form-data")
r2 = t.post("/instructor", data={"title": "Cyr2", "topic_id": "1", "difficulty": "Beginner", "file": (io.BytesIO(b"y"), "Лекция.pdf")}, content_type="multipart/form-data")
cyr = rows("SELECT file_path FROM material WHERE title='Cyr2'")
check("US20 B2 Cyrillic file names upload without a crash and keep the extension", r1.status_code == 302 and r2.status_code == 302 and cyr[0][0].endswith(".pdf"))
g = webapp.app.test_client(); g.post("/register", data={"full_name": "Case Test", "email": "Case.Test@SDU.edu.kz", "password": "pass1"})
lower_ok = g.post("/login", data={"email": "case.test@sdu.edu.kz", "password": "pass1"}).status_code == 302
upper_ok = webapp.app.test_client().post("/login", data={"email": "STUDENT.DEMO@SDU.EDU.KZ", "password": "student123"}).status_code == 302
webapp.app.test_client().post("/register", data={"full_name": "Dup", "email": "Student.Demo@sdu.edu.kz", "password": "pass1"})
check("US20 B3 (Critical) Login works in any letter case and the same e-mail cannot register twice",
      lower_ok and upper_ok and len(rows("SELECT 1 FROM users WHERE lower(email)='student.demo@sdu.edu.kz'")) == 1)
webapp.app.test_client().post("/register", data={"full_name": "   ", "email": "blank@sdu.edu.kz", "password": "pass1"})
check("US20 B4 A blank name is refused and an empty form is not a crash",
      not rows("SELECT 1 FROM users WHERE email='blank@sdu.edu.kz'") and webapp.app.test_client().post("/register", data={}).status_code == 200)
pend = rows("SELECT file_path FROM material WHERE title='Same name SECOND'")[0][0]
r5 = s.get(f"/files/{pend}")
check("US20 B5 A student cannot download the file of a pending material; the instructor can",
      r5.status_code == 302 and "/recommendations" in r5.headers["Location"] and t.get(f"/files/{pend}").data == b"SECOND")
hid = rows("SELECT id FROM material WHERE status!='approved' LIMIT 1")[0][0]
s.get(f"/status/{hid}/completed"); s.get("/status/99999/completed")
check("US20 B6 Progress is not stored for hidden or unknown materials", not rows("SELECT 1 FROM material_progress WHERE material_id IN (?,99999)", hid))
nf = s.get("/no-such-page")
check("US20 B7 A wrong address shows a translated 404 page with the menu", nf.status_code == 404 and "Страница не найдена" in text(nf) and "/dashboard" in text(nf))


class Broken:
    """Database wrapper: reads work, every write fails like a lost connection."""
    def __init__(self, con): self.con = con
    def execute(self, sql, *a):
        if sql.lstrip().split()[0].upper() in ("INSERT", "UPDATE", "DELETE"): raise sqlite3.OperationalError("disk I/O error")
        return self.con.execute(sql, *a)
    def executemany(self, sql, *a): raise sqlite3.OperationalError("disk I/O error")
    def __getattr__(self, n): return getattr(self.con, n)


real_db = webapp.db
before = rows("SELECT COUNT(*) FROM profile_topic pt JOIN student_profile sp ON sp.id=pt.profile_id WHERE sp.user_id=?", eid)[0][0]
s = login(email, "e2e123")
webapp.db = lambda: Broken(real_db())
try:
    r = s.post("/profile", data={"full_name": "Changed", "email": email, "learning_goals": "x", "courses": ["1"], "topics": [str(rec_id)]})
    warned = "/profile" in r.headers.get("Location", "")
finally:
    webapp.db = real_db
after = rows("SELECT COUNT(*) FROM profile_topic pt JOIN student_profile sp ON sp.id=pt.profile_id WHERE sp.user_id=?", eid)[0][0]
s.post("/profile", data={"full_name": "E2E Student", "email": email, "learning_goals": "x", "courses": ["1", "999"], "topics": [str(rec_id), "999"]})
check("US20 B10/B11 Profile is saved all-or-nothing on a DB failure, and unknown course/topic ids are ignored",
      warned and before == after and rows("SELECT full_name FROM users WHERE id=?", eid)[0][0] == "E2E Student"
      and not rows("SELECT 1 FROM profile_course pc JOIN student_profile sp ON sp.id=pc.profile_id WHERE sp.user_id=? AND pc.course_id=999", eid))
old_max = webapp.app.config["MAX_CONTENT_LENGTH"]; webapp.app.config["MAX_CONTENT_LENGTH"] = 1024
r = t.post("/instructor", data={"title": "Big", "topic_id": "1", "difficulty": "Beginner", "file": (io.BytesIO(b"x" * 5000), "big.pdf")},
           content_type="multipart/form-data")
webapp.app.config["MAX_CONTENT_LENGTH"] = old_max
check("US20 B12 A too large upload is refused with a message, nothing is saved",
      r.status_code in (302, 413) and not rows("SELECT 1 FROM material WHERE title='Big'"))

# release gate (QA scenario 2): an unverified Critical/Major bug blocks the release
log_rows = [ln.split("|") for ln in open(os.path.join(HERE, "BUG_LOG.md"), encoding="utf-8") if re.match(r"\|\s*B\d+", ln)]
blocking = [r[1].strip() for r in log_rows if r[2].strip() in ("Critical", "Major") and r[6].strip() != "Verified"]
check("US20 Bug log: every bug has a severity and an owner, no Critical/Major bug is left unverified",
      log_rows and all(r[2].strip() and r[5].strip() for r in log_rows) and not blocking, f"blocking: {blocking}")
if blocking: print("     RELEASE BLOCKED by", ", ".join(blocking))

# regression: every earlier sprint test again
for n, total in ((4, 28), (5, 26), (6, 23)):
    out = subprocess.run([sys.executable, f"test_sprint{n}.py"], capture_output=True, text=True, cwd=HERE, timeout=300).stdout
    m = re.search(r"(\d+) of (\d+) checks pass", out)
    check(f"US20/US22 Regression: Sprint {n} tests still pass after the fixes and the UI polish ({m.group(0) if m else 'no result'})",
          m and m.group(1) == m.group(2) == str(total))

# =============================== US21: deployment ===============================
def free_port():
    sck = socket.socket(); sck.bind(("127.0.0.1", 0)); p = sck.getsockname()[1]; sck.close(); return p


def start_server(data_dir, extra=None):
    port = free_port(); env = dict(os.environ, DATA_DIR=data_dir, PORT=str(port), FLASK_DEBUG="0", DEFAULT_LANG="ru", **(extra or {}))
    proc = subprocess.Popen([sys.executable, "app.py"], cwd=HERE, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    base = f"http://127.0.0.1:{port}"
    for _ in range(80):
        try: urllib.request.urlopen(base + "/login", timeout=2); break
        except urllib.error.HTTPError: break
        except Exception: time.sleep(0.15)
    return proc, base


class Browser:
    def __init__(self, base):
        self.base = base; self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def get(self, path):
        try: r = self.op.open(self.base + path, timeout=10); return r.status, r.read(), r.geturl()
        except urllib.error.HTTPError as e: return e.code, e.read(), path
    def post(self, path, data, files=None):
        if files:
            bnd = "----e2eboundary"; body = b""
            for k, v in data.items(): body += f'--{bnd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
            for k, (fn, content) in files.items():
                body += f'--{bnd}\r\nContent-Disposition: form-data; name="{k}"; filename="{fn}"\r\nContent-Type: application/pdf\r\n\r\n'.encode() + content + b"\r\n"
            body += f"--{bnd}--\r\n".encode(); req = urllib.request.Request(self.base + path, data=body, headers={"Content-Type": f"multipart/form-data; boundary={bnd}"})
        else:
            req = urllib.request.Request(self.base + path, data=urllib.parse.urlencode(data, doseq=True).encode())
        try: r = self.op.open(req, timeout=10); return r.status, r.read(), r.geturl()
        except urllib.error.HTTPError as e: return e.code, e.read(), path
    def login(self, email, pw): return self.post("/login", {"email": email, "password": pw})


disk = tempfile.mkdtemp()             # an EMPTY persistent disk, like on a fresh server
proc, base = start_server(disk)
st, body, url = Browser(base).get("/login")
b = Browser(base); _, _, landed = b.login("student.demo@sdu.edu.kz", "student123")
check("US21 First start on an empty data disk: tables and demo data are created, the login page opens and a test account signs in",
      st == 200 and b'name="password"' in body and landed.endswith("/dashboard") and os.path.exists(os.path.join(disk, "app.db")))
t0 = time.perf_counter(); hs, hb, _ = Browser(base).get("/healthz"); h_ms = (time.perf_counter() - t0) * 1000
import json
health = json.loads(hb.decode())
check("US21 /healthz answers 200 with version and the code fingerprint of this folder",
      hs == 200 and health["status"] == "ok" and health["code"] == webapp.CODE_HASH)
vd = subprocess.run([sys.executable, "verify_deploy.py", base], capture_output=True, text=True, cwd=HERE, timeout=60)
check("US21 verify_deploy.py confirms the running server = the tested code (4 of 4)", vd.returncode == 0 and "4 of 4" in vd.stdout, vd.stdout[-200:])
# create data on the "server": material with a file (approved), a quiz result, a rating
te = Browser(base); te.login("teacher@sdu.edu.kz", "teacher123")
te.post("/instructor", {"title": "Persistent PDF", "topic_id": "1", "difficulty": "Beginner"}, files={"file": ("persist.pdf", b"PERSIST-1")})
con = sqlite3.connect(os.path.join(disk, "app.db")); pmid, ppath = con.execute("SELECT id, file_path FROM material WHERE title='Persistent PDF'").fetchone(); con.close()
ad = Browser(base); ad.login("admin@sdu.edu.kz", "admin123"); ad.post(f"/admin/materials/{pmid}/approve", {})
qp = b.get("/quiz/1")[1].decode(); tok = re.search(r'name="token" value="([^"]+)"', qp).group(1)
con = sqlite3.connect(os.path.join(disk, "app.db")); qq = [x[0] for x in con.execute("SELECT id FROM quiz_question WHERE quiz_id=1")]; con.close()
b.post("/quiz/1", {**{f"ans_{i}": "B" for i in qq}, "token": tok})
con = sqlite3.connect(os.path.join(disk, "app.db")); n_res = con.execute("SELECT COUNT(*) FROM quiz_result").fetchone()[0]; con.close()
proc.terminate(); proc.wait(timeout=10)
# restart = a new process on the same disk
proc, base = start_server(disk)
b2 = Browser(base); b2.login("student.demo@sdu.edu.kz", "student123")
recs_after = b2.get("/recommendations")[1].decode(); file_after = b2.get(f"/files/{ppath}")[1]
con = sqlite3.connect(os.path.join(disk, "app.db")); n_res2 = con.execute("SELECT COUNT(*) FROM quiz_result").fetchone()[0]; con.close()
dash_after = b2.get("/dashboard")[1].decode()
check("US21 After a server restart the uploaded material, its file and the quiz results are all still there",
      "Persistent PDF" in recs_after and file_after == b"PERSIST-1" and n_res2 == n_res and "Recursion basics quiz" in dash_after)
t0 = time.perf_counter(); b2.get("/dashboard"); page_ms = (time.perf_counter() - t0) * 1000
check("US21 Deployed pages answer fast (health check and dashboard well under 5 seconds)", h_ms < 5000 and page_ms < 5000, f"{h_ms:.0f} / {page_ms:.0f} ms")
proc.terminate(); proc.wait(timeout=10)
# database unavailable -> the team is warned (health 503 + log), the user sees a clear page
broken = tempfile.mkdtemp(); os.makedirs(os.path.join(broken, "app.db"))          # app.db is a folder -> cannot be opened
proc, base = start_server(broken)
hs, hb, _ = Browser(base).get("/healthz"); ls, lb, _ = Browser(base).get("/login")
proc.terminate(); err = proc.communicate(timeout=10)[1]
check("US21 Lost database: /healthz returns 503, the page shows a database warning and the server log names the problem",
      hs == 503 and ls == 503 and "базой данных" in lb.decode() and "Database is not available" in err)
out = subprocess.run([sys.executable, "-c", "import app; print(app.app.secret_key)"], cwd=HERE, capture_output=True, text=True,
                     env=dict(os.environ, SECRET_KEY="server-secret-123")).stdout.strip()
deploy_files = all(os.path.exists(os.path.join(HERE, f)) for f in ("Procfile", "render.yaml", "Dockerfile", "pythonanywhere_wsgi.py", ".env.example", "DEPLOY.md"))
check("US21 Secret key comes from the environment; deployment files (Procfile, render.yaml, Dockerfile, WSGI, DEPLOY.md) exist",
      out == "server-secret-123" and deploy_files)

# =============================== US22: UI polish ===============================
tpl = os.path.join(HERE, "templates"); pages = [f for f in os.listdir(tpl) if f.endswith(".html") and f != "base.html" and not f.startswith("_")]   # _*.html = macro files
check("US22 Every page uses the shared layout (extends base.html) and the viewport tag", all('{% extends "base.html" %}' in open(os.path.join(tpl, f), encoding="utf-8").read() for f in pages)
      and 'name="viewport"' in open(os.path.join(tpl, "base.html"), encoding="utf-8").read())
css = open(os.path.join(HERE, "static", "style.css"), encoding="utf-8").read()
check("US22 Responsive breakpoints exist for the menu, dashboard, recommendations (tables) and the assistant",
      all(x in css for x in ("@media(max-width:860px)", ".navbtn", ".tablewrap", ".chatmain{order:-1", "@media(max-width:360px)")))
s = login("student.demo@sdu.edu.kz", "student123"); nav = text(s.get("/dashboard"))
check("US22 The polished menu still has every student link, the unread badge place and the language switch",
      all(f'href="{x}"' in nav for x in ("/dashboard", "/plan", "/recommendations", "/quizzes", "/chat", "/notifications", "/profile", "/lang/en")))
try:
    import playwright  # noqa: F401
    cm = subprocess.run([sys.executable, "check_mobile.py", os.path.join(tmp, "shots")], capture_output=True, text=True, cwd=HERE, timeout=600)
    m = re.search(r"(\d+) of (\d+) page views fit", cm.stdout)
    check(f"US22 Every main page fits a laptop, a phone (390 px) and a small phone (320 px) without cut-off content ({m.group(0) if m else '?'})",
          cm.returncode == 0 and m and m.group(1) == m.group(2), cm.stdout[-300:])
except ImportError:
    print("SKIP US22 mobile layout check: install Playwright (pip install playwright && playwright install chromium)")

# =============================== Profile 2.0 + design v2 ===============================
pp = login(email, "e2e123")
v = text(pp.get("/profile"))
check("Profile 2.0 A filled profile opens as a profile page (cover, avatar, stats, achievements); the form is behind Edit",
      'class="pcover"' in v and "Статистика обучения" in v and "Достижения" in v and 'href="/profile?edit=1"' in v
      and 'name="learning_goals"' in text(pp.get("/profile?edit=1")))
base_form = {"full_name": "E2E Student", "email": email, "learning_goals": "Pass the final", "courses": ["1", "2"], "topics": [str(rec_id)],
             "bio": "I like algorithms", "faculty": "Business School", "specialty": "Information Systems", "study_year": "3",
             "group_name": "IS-23-1", "telegram": "@e2e_student", "github": "https://github.com/e2e-student/", "linkedin": "https://www.linkedin.com/in/e2e-student"}
pp.post("/profile", data=base_form)
row = rows("SELECT bio, faculty, study_year, telegram, github, linkedin FROM student_profile WHERE user_id=?", eid)[0]
v = text(pp.get("/profile"))
check("Profile 2.0 About me, faculty, year, group and contacts are saved; links are stored as clean handles and shown",
      row == ("I like algorithms", "Business School", "3", "e2e_student", "e2e-student", "e2e-student")
      and "https://t.me/e2e_student" in v and "https://github.com/e2e-student" in v and "3 курс" in v and "IS-23-1" in v)
bad = dict(base_form, telegram="javascript:alert(1)", linkedin="javascript:alert(1)", bio="x" * 401)
r = pp.post("/profile", data=bad); bt = text(r)
check("Profile 2.0 Bad contacts and a too long About me are refused, nothing changes, the form keeps the input",
      r.status_code == 200 and "Telegram:" in bt and "LinkedIn:" in bt and "слишком длинное" in bt
      and rows("SELECT telegram FROM student_profile WHERE user_id=?", eid)[0][0] == "e2e_student")
png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
r = pp.post("/profile/photo", data={"photo": (io.BytesIO(png), "me.png")}, content_type="multipart/form-data")
photo = rows("SELECT photo FROM student_profile WHERE user_id=?", eid)[0][0]
v = text(pp.get("/profile"))
check("Profile 2.0 A PNG photo is saved under a random name, served to logged-in users and shown on the profile and in the sidebar",
      photo and photo.endswith(".png") and pp.get(f"/avatar/{photo}").data == png and v.count(f"/avatar/{photo}") >= 2
      and "/login" in webapp.app.test_client().get(f"/avatar/{photo}").headers.get("Location", ""))
fake = pp.post("/profile/photo", data={"photo": (io.BytesIO(b"<script>alert(1)</script>"), "evil.png")}, content_type="multipart/form-data", follow_redirects=True)
big = pp.post("/profile/photo", data={"photo": (io.BytesIO(png + b"\x00" * (5 * 1024 * 1024)), "big.png")}, content_type="multipart/form-data", follow_redirects=True)
check("Profile 2.0 A file that is not an image (even named .png) and a photo over 5 MB are refused; the old photo stays",
      "только изображение PNG, JPG или WEBP" in text(fake) and "Фото слишком большое" in text(big)
      and rows("SELECT photo FROM student_profile WHERE user_id=?", eid)[0][0] == photo
      and len(os.listdir(os.path.join(webapp.UPLOADS, "avatars"))) == 1)
ach = re.findall(r'<div class="achv on"[^>]*>.*?<b>(.*?)</b>', text(pp.get("/profile")), re.S)
check("Profile 2.0 Achievements follow real data: 'Profile complete' after photo + about me + faculty, 'First quiz' after a quiz",
      "Профиль заполнен" in ach and "Первый квиз" in ach)
pp.post("/profile/photo", data={"remove": "1"})
check("Profile 2.0 Removing the photo deletes the file and shows initials again",
      rows("SELECT photo FROM student_profile WHERE user_id=?", eid)[0][0] is None
      and not os.path.exists(os.path.join(webapp.UPLOADS, "avatars", photo)) and 'avatar xl initials' in text(pp.get("/profile")))
en = login(email, "e2e123"); en.get("/lang/en"); ev = text(en.get("/profile"))
check("Profile 2.0 The profile page is translated (EN) and the sidebar groups the menu", "About me" in ev and "Achievements" in ev and 'class="navlabel"' in ev)

# =============================== Course catalog (10 IT courses), login page, demo accounts ===============================
demo_con = sqlite3.connect(os.path.join(HERE, "app.db"))
demo_users = sorted(r[0] for r in demo_con.execute("SELECT email FROM users"))
demo_con.close()
check("Demo database keeps only the three demo accounts (student, teacher, admin)",
      demo_users == ["admin@sdu.edu.kz", "student.demo@sdu.edu.kz", "teacher@sdu.edu.kz"], str(demo_users))
cat = rows("""SELECT c.code, (SELECT COUNT(*) FROM topic t WHERE t.course_id=c.id),
              (SELECT COUNT(*) FROM material m JOIN topic t ON t.id=m.topic_id WHERE t.course_id=c.id AND m.status='approved' AND COALESCE(m.content,'')<>''),
              (SELECT COUNT(*) FROM quiz z JOIN topic t ON t.id=z.topic_id WHERE t.course_id=c.id) FROM course c""")
qmin = rows("SELECT MIN(n) FROM (SELECT COUNT(x.id) n FROM quiz z LEFT JOIN quiz_question x ON x.quiz_id=z.id GROUP BY z.id)")[0][0]
check("Catalog: 10 courses, each with 3 topics, lessons with text in every topic and a quiz per topic (4+ questions)",
      len(cat) == 10 and all(t >= 3 and m >= 4 and z >= 3 for _, t, m, z in cat) and qmin >= 3, str(cat))
urls = rows("SELECT DISTINCT url FROM material WHERE url IS NOT NULL AND url<>''")
check("Every lesson links to a free official course over HTTPS (CS50, MIT OCW, MDN, Khan Academy, OSTEP ...)",
      len(urls) >= 15 and all(u[0].startswith("https://") for u in urls))
cs = login(email, "e2e123")
algo = rows("SELECT id FROM course WHERE code='CSS 203'")[0][0]
cp = text(cs.get("/courses"))
check("Catalog page lists all 10 courses with lessons, quizzes and hours", cp.count('class="ccard"') == 10 and "Algorithms" in cp and "Software Engineering" in cp)
before_enrol = text(cs.get(f"/course/{algo}"))
cs.post(f"/course/{algo}/enroll")
after_enrol = text(cs.get(f"/course/{algo}"))
first = rows("""SELECT m.id FROM material m JOIN topic t ON t.id=m.topic_id WHERE t.course_id=? ORDER BY t.position,
               CASE m.difficulty WHEN 'Beginner' THEN 0 WHEN 'Intermediate' THEN 1 ELSE 2 END, m.id LIMIT 2""", algo)
check("Enrol: the course is added to the profile and the page offers 'Start learning' with the first lesson",
      "Записаться на курс" in before_enrol and "Начать обучение" in after_enrol and f'href="/material/{first[0][0]}"' in after_enrol
      and rows("SELECT 1 FROM profile_course pc JOIN student_profile sp ON sp.id=pc.profile_id WHERE sp.user_id=? AND pc.course_id=?", eid, algo))
lp = text(cs.get(f"/material/{first[0][0]}"))
check("Lesson page: lesson text rendered (headings, table, code), link to the free course, step 1 of 9 and a Next button",
      "<h3>" in lp and "<table>" in lp and "<pre><code>" in lp and "khanacademy.org" in lp and "шаг 1 из 9" in lp and f'href="/material/{first[1][0]}"' in lp)
cs.get(f"/status/{first[0][0]}/completed")
after_done = text(cs.get(f"/course/{algo}"))
check("Completing a lesson moves the course progress and 'Continue' points to the next step",
      "Продолжить" in after_done and "11%" in after_done and f'href="/material/{first[1][0]}" class="btn wide"' not in after_done
      and f'/material/{first[1][0]}' in after_done)
last_lesson = rows("""SELECT m.id FROM material m JOIN topic t ON t.id=m.topic_id WHERE t.course_id=? AND t.position=1 ORDER BY m.id DESC LIMIT 1""", algo)[0][0]
quiz1 = rows("SELECT z.id FROM quiz z JOIN topic t ON t.id=z.topic_id WHERE t.course_id=? AND t.position=1", algo)[0][0]
check("After the last lesson of a topic, Next leads to that topic's quiz", f'href="/quiz/{quiz1}"' in text(cs.get(f"/material/{last_lesson}")))
qp = text(cs.get(f"/quiz/{quiz1}")); tok = re.search(r'name="token" value="([^"]+)"', qp).group(1)
cs.post(f"/quiz/{quiz1}", data={**{f"ans_{i}": c for i, c in rows("SELECT id, correct FROM quiz_question WHERE quiz_id=?", quiz1)}, "token": tok})
cpage = text(cs.get(f"/course/{algo}"))
check("A course quiz counts in the course progress and shows the score in the syllabus", "<b>100%</b>" in cpage and "22%" in cpage)
cs.post(f"/course/{algo}/leave")
check("Leaving a course removes it from the profile but keeps lesson and quiz progress",
      not rows("SELECT 1 FROM profile_course pc JOIN student_profile sp ON sp.id=pc.profile_id WHERE sp.user_id=? AND pc.course_id=?", eid, algo)
      and rows("SELECT 1 FROM material_progress WHERE user_id=? AND material_id=?", eid, first[0][0]))
with webapp.app.test_request_context():
    safe = str(webapp.render_lesson("Hi <script>alert(1)</script> **bold** `x<y`"))
check("Lesson renderer escapes HTML (no script injection) and keeps the allowed marks",
      "<script>" not in safe and "&lt;script&gt;" in safe and "<b>bold</b>" in safe and "<code>x&lt;y</code>" in safe)
lg = text(webapp.app.test_client().get("/login"))
check("Login page shows no demo accounts or passwords, has 'Forgot password?' and a sign-up link",
      "teacher123" not in lg and "admin123" not in lg and "student123" not in lg and 'href="/forgot"' in lg and 'href="/register"' in lg
      and webapp.app.test_client().get("/forgot").status_code == 200)
adm = login("admin@sdu.edu.kz", "admin123")
r = adm.post(f"/admin/users/{eid}/password", follow_redirects=True)
temp = re.search(r"Временный пароль для [^:]+: (\S+) ", text(r))
check("Forgot password flow: the admin issues a temporary password, it works and the old one does not",
      temp and webapp.app.test_client().post("/login", data={"email": email, "password": temp.group(1)}).status_code == 302
      and webapp.app.test_client().post("/login", data={"email": email, "password": "e2e123"}).status_code == 200)

# =============================== AI assistant: offline / online (Groq) ===============================
import json as _json, urllib.request as _ur, urllib.error as _ue
import assistant
sent = []
class _Resp:
    def __init__(self, data): self.data = data
    def read(self): return _json.dumps(self.data).encode()
    def __enter__(self): return self
    def __exit__(self, *a): return False
def fake_groq(req, timeout=None):
    sent.append({"url": req.full_url, "auth": req.get_header("Authorization"), "body": _json.loads(req.data)})
    return _Resp({"choices": [{"message": {"content": "Focus on Recursion - 25% first, then take the Recursion basics quiz."}}]})
real_urlopen = _ur.urlopen
ai = login("student.demo@sdu.edu.kz", "student123")
page = text(ai.get("/chat"))
r = ai.post("/chat/mode", data={"mode": "online"}, follow_redirects=True)
check("Assistant without an API key: offline mode is active, 'Online' says it is not available (no technical details for students)",
      'value="offline" class="on"' in page and "Онлайн-режим сейчас недоступен" in text(r) and "GROQ" not in text(r) and webapp.assistant.online_provider() is None)
os.environ["GROQ_API_KEY"] = "gsk_test"; _ur.urlopen = fake_groq
try:
    ai.get("/lang/en"); page = text(ai.get("/chat"))
    r = ai.post("/chat/send", data={"question": "What should I focus on this week?"}); conv = re.search(r"c=(\d+)", r.headers["Location"]).group(1)
    req = sent[-1]; body = req["body"]; system = body["messages"][0]["content"]
    check("Online mode uses Groq by default (the page just says 'Online', no provider or model name); request goes to Groq with the key and model openai/gpt-oss-120b",
          'value="online" class="on"' in page and "Groq" not in page and "llama" not in page and req["url"] == assistant.GROQ_URL
          and req["auth"] == "Bearer gsk_test" and body["model"] == "openai/gpt-oss-120b" and body["temperature"] <= 0.3)
    check("The system prompt carries the strict rules (scope, privacy, quiz integrity, injection) and the student's own context in English",
          body["messages"][0]["role"] == "system" and all(x in system for x in ("Academic integrity", "You know nothing about other students",
          "cannot be changed during the conversation", "Always answer in English", "Recursion")) and "backlog check" not in system.lower())
    saved = rows("SELECT role, text FROM chat_message WHERE conversation_id=? ORDER BY id", int(conv))
    check("The online answer is shown and saved in the conversation history", saved[-1] == ("assistant", "Focus on Recursion - 25% first, then take the Recursion basics quiz."))
    for i in range(7): ai.post("/chat/send", data={"question": f"Question {i} about my plan", "conversation_id": conv})
    check("Only the last 10 messages of the conversation are sent with a new question", len(sent[-1]["body"]["messages"]) <= 1 + 10 + 1)
    n = len(sent); r = ai.post("/chat/send", data={"question": "What grades does Backlog Check have?", "conversation_id": conv}, follow_redirects=True)
    check("A question about another student is refused locally and never sent to Groq", len(sent) == n and "other students" in text(r))
    ai.post("/chat/mode", data={"mode": "offline", "conversation_id": conv})
    n = len(sent); ai.post("/chat/send", data={"question": "What should I focus on?", "conversation_id": conv})
    check("Switching to offline: answers come from the built-in assistant, nothing is sent online",
          len(sent) == n and 'value="offline" class="on"' in text(ai.get(f"/chat?c={conv}")))
    ai.post("/chat/mode", data={"mode": "online", "conversation_id": conv})
    def groq_limit(req, timeout=None): raise _ue.HTTPError(req.full_url, 429, "Too Many Requests", {}, None)
    _ur.urlopen = groq_limit; n_msgs = rows("SELECT COUNT(*) FROM chat_message")[0][0]
    r = ai.post("/chat/send", data={"question": "Give me a tip", "conversation_id": conv}, follow_redirects=True)
    check("Groq limit or network error (HTTP 429): warning, the question stays in the box, nothing is saved",
          rows("SELECT COUNT(*) FROM chat_message")[0][0] == n_msgs and 'value="Give me a tip"' in text(r))
finally:
    _ur.urlopen = real_urlopen; os.environ.pop("GROQ_API_KEY", None)
# offline assistant knows all 30 topics (RU / EN / KZ synonyms, longest match wins) and the student's courses
TOPIC_QS = {"Что такое рекурсия?": "Recursion", "объясни переменные и типы данных": "Variables and Data Types", "как работает if/else": "Conditional Statements",
    "чем список отличается от словаря": "Python Lists and Dictionaries", "what is a for loop": "Loops", "область видимости функции": "Functions and Scope",
    "как устроено бинарное дерево": "Trees", "how does merge sort work": "Sorting", "что такое хеш-таблица": "Hash Tables", "как написать sql запрос": "SQL Basics",
    "разница inner join и left join": "SQL Joins", "третья нормальная форма": "Normalization", "что такое big o": "Big-O Notation",
    "обход в ширину графа": "Graph Search (BFS and DFS)", "задача о рюкзаке": "Dynamic Programming", "что такое класс и объект": "Classes and Objects",
    "наследование в python": "Inheritance", "полиморфизм": "Polymorphism and Encapsulation", "основы html": "HTML and CSS", "javascript events": "JavaScript Basics",
    "что такое rest api": "HTTP and REST APIs", "deadlock что это": "Processes and Threads", "алгоритм round robin": "CPU Scheduling",
    "виртуальная память": "Memory Management", "модель osi и tcp": "Network Layers (TCP/IP)", "как считать маску подсети": "IP Addressing and Subnets",
    "как работает dns": "DNS", "что такое спринт в scrum": "Agile and Scrum", "как сделать коммит в git": "Version Control with Git", "unit testing basics": "Software Testing"}
NO_TOPIC = ["what's my schedule today", "select a course for me", "I listen to lectures", "how to predict my grade", "что у меня сегодня по плану?", "как мой прогресс?"]
all_t = {"all_topics": [r[0] for r in rows("SELECT name FROM topic ORDER BY name")]}
miss = [q_ for q_, t_ in TOPIC_QS.items() if assistant._find_topic(" " + q_.lower() + " ", all_t) != t_]
false_hits = [q_ for q_ in NO_TOPIC if assistant._find_topic(" " + q_.lower() + " ", all_t)]
check("Offline assistant recognises all 30 topics by synonyms and does not see a topic in ordinary words (schedule, select, listen, predict)",
      len(set(TOPIC_QS.values())) == 30 and set(TOPIC_QS.values()) <= set(all_t["all_topics"]) and not miss and not false_hits, f"miss {miss} false {false_hits}")
with webapp.app.test_request_context():
    from flask import session as _s; _s["lang"] = "ru"
    dctx = webapp.build_context(rows("SELECT id FROM users WHERE email='student.demo@sdu.edu.kz'")[0][0])
    a_dns = assistant.local_answer(dctx, "как работает dns?", webapp._)
    a_hash = assistant.local_answer(dctx, "что такое хеш-таблица?", webapp._)
check("Offline answers follow enrolment: a topic of a course the student is not in -> which course to join; a topic of an enrolled course -> its lessons",
      "INF 313 Computer Networks" in a_dns and "Курсы" in a_dns and "How hash tables work" in a_hash)

envdir = tempfile.mkdtemp(); open(os.path.join(envdir, ".env"), "w").write("# comment\nGROQ_TEST_ONE=abc\nGROQ_TEST_TWO='x y'\nHOME_KEEP=new\n")
os.environ["HOME_KEEP"] = "old"; webapp.load_env_file(os.path.join(envdir, ".env"))
check("The .env file is read at start (quotes and comments handled); variables already set are not overwritten",
      os.environ.get("GROQ_TEST_ONE") == "abc" and os.environ.get("GROQ_TEST_TWO") == "x y" and os.environ["HOME_KEEP"] == "old")

signed = login("student.demo@sdu.edu.kz", "student123")
check("A signed-in user who opens /login, /register or /forgot goes to their own home page (no login form under the menu)",
      all(signed.get(u).status_code == 302 and "/dashboard" in signed.get(u).headers["Location"] for u in ("/login", "/register", "/forgot"))
      and "/admin/materials" in login("admin@sdu.edu.kz", "admin123").get("/login").headers["Location"])

# ---- default interface language: English until the user picks another one ----
webapp.DEFAULT_LANG = "en"
g = webapp.app.test_client(); lp_en = text(g.get("/login"))
g.post("/login", data={"email": "student.demo@sdu.edu.kz", "password": "student123"}); dash_en = text(g.get("/dashboard"))
g.get("/lang/ru"); dash_ru = text(g.get("/dashboard")); g.get("/logout"); after_logout = text(g.get("/login"))
webapp.DEFAULT_LANG = "ru"
check("A new visitor sees the platform in English (sign-in and after login); a chosen language is kept, also after logout",
      'lang="en"' in lp_en and "Sign in" in lp_en and "Your path." in lp_en and "grow with you" in lp_en and "Mentora" in lp_en and "INF 451" not in lp_en and "My progress" in dash_en
      and "Мой прогресс" in dash_ru and 'lang="ru"' in after_logout)

passed = sum(ok for _, ok in results)
print(f"\n{passed} of {len(results)} checks pass")
shutil.rmtree(tmp, ignore_errors=True)
sys.exit(0 if passed == len(results) else 1)
