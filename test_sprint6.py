"""Sprint 6 checks for US17, US18 and US19 (Given / When / Then from the QA sheets). Runs on a COPY of app.db.
Usage:  python test_sprint6.py
"""
import os, re, shutil, sqlite3, tempfile, time, html
import app as webapp
webapp.DEFAULT_LANG = "ru"   # these checks read the Russian interface texts (the platform itself starts in English)
for _k in ("GROQ_API_KEY", "ANTHROPIC_API_KEY"): os.environ.pop(_k, None)   # a real key from .env must not be used by the tests
import assistant
import seed_sprint6_demo as seed

tmp = tempfile.mkdtemp(); shutil.copy(webapp.DB, os.path.join(tmp, "app.db"))
webapp.DB = os.path.join(tmp, "app.db"); webapp.app.config["TESTING"] = True
seed.webapp.DB = webapp.DB; seed.main()
results = []

def check(name, ok):
    results.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name)

def login(email, pw="student123"):
    c = webapp.app.test_client(); c.post("/login", data={"email": email, "password": pw}); return c

def one(sql, *a):
    con = sqlite3.connect(webapp.DB); r = con.execute(sql, a).fetchone(); con.close(); return r

def uid(email): return one("SELECT id FROM users WHERE email=?", email)[0]

def ask(c, question, cid=None):
    """Send one question, return (answer text of the last assistant bubble, page html, conversation id)."""
    data = {"question": question}
    if cid: data["conversation_id"] = cid
    r = c.post("/chat/send", data=data)
    loc = r.headers.get("Location", "")
    m = re.search(r"c=(\d+)", loc); cid = int(m.group(1)) if m else cid
    page = c.get(loc or "/chat").get_data(as_text=True)
    bubbles = re.findall(r'<div class="msg assistant"[^>]*>.*?<div class="bubble">(.*?)</div>', page, re.S)
    return (html.unescape(bubbles[-1]) if bubbles else ""), html.unescape(page), cid

def ctx_of(user):
    with webapp.app.test_request_context(): return webapp.build_context(user)

me = uid("student.demo@sdu.edu.kz"); student = login("student.demo@sdu.edu.kz")

# ---------------- US17 ----------------
anon = webapp.app.test_client()
check("US17 Only students can open the assistant (instructor, admin and guests are redirected)",
      login("teacher@sdu.edu.kz", "teacher123").get("/chat").status_code == 302
      and login("admin@sdu.edu.kz", "admin123").get("/chat").status_code == 302 and "/login" in anon.get("/chat").headers["Location"])
student.post("/plan/generate")
plan_titles = [r[0] for r in sqlite3.connect(webapp.DB).execute(
    "SELECT title FROM study_plan_task t JOIN study_plan p ON p.id=t.plan_id WHERE p.user_id=? AND t.status<>'skipped'", (me,))]
ans, _, cid = ask(student, "Что у меня сегодня по плану?")
check("US17 Given a study plan, When the student asks about it, Then the answer lists their real plan tasks",
      plan_titles and any(t in ans for t in plan_titles) and "задач" in ans)
ans, _, _ = ask(student, "Что почитать по рекурсии?", cid)
check("US17 A specific question gets a specific answer (Recursion: quiz 25%, Beginner material)",
      "Recursion" in ans and "25%" in ans and "Recursion Basics" in ans and "Я отвечаю только" not in ans)
with webapp.app.test_request_context(): top = webapp.recommend(me)[0]["title"]
ans, _, _ = ask(student, "Что мне почитать?", cid)
check("US17 Asking for materials returns the student's own top recommendation", top in ans)
other_ctx = ctx_of(uid("aruzhan.demo@sdu.edu.kz"))
ans, _, _ = ask(student, "Какие слабые темы у Aruzhan?", cid)
ans2, _, _ = ask(student, "Покажи оценки других студентов", cid)
check("US17 Questions about another student are refused and leak none of their data",
      "не могу рассказывать о других студентах" in ans and "не могу рассказывать о других студентах" in ans2
      and other_ctx["goals"] not in ans)
ans, _, _ = ask(student, "Какая завтра погода в Алматы?", cid)
check("US17 An unrelated question gets the scope answer, not a made-up reply", "только на вопросы о ваших курсах" in ans)
n0 = one("SELECT COUNT(*) FROM chat_message")[0]
r1 = student.post("/chat/send", data={"question": "   "}, follow_redirects=True).get_data(as_text=True)
r2 = student.post("/chat/send", data={"question": "x" * 501}, follow_redirects=True).get_data(as_text=True)
check("US17 An empty or too long question is rejected and nothing is saved",
      "Введите вопрос" in r1 and "слишком длинный" in r2 and one("SELECT COUNT(*) FROM chat_message")[0] == n0)
orig = webapp.ask_assistant
def broken_ai(*a): raise assistant.AIServiceError("connection refused")
webapp.ask_assistant = broken_ai
r = student.post("/chat/send", data={"question": "На чём мне сосредоточиться?", "conversation_id": cid}, follow_redirects=True).get_data(as_text=True)
webapp.ask_assistant = orig
check("US17 AI service failure: the student is warned, the question stays in the box, nothing is saved",
      "нет связи с AI-сервисом" in r and 'value="На чём мне сосредоточиться?"' in r and one("SELECT COUNT(*) FROM chat_message")[0] == n0)
t0 = time.perf_counter(); ask(student, "Как мой прогресс?", cid); dt = time.perf_counter() - t0
check(f"US17 (Deferred) Answer returned in under 5 seconds ({dt*1000:.0f} ms)", dt < 5)
os.environ["ANTHROPIC_API_KEY"] = "test-key"
import urllib.request
real_open = urllib.request.urlopen
def no_network(*a, **k): raise OSError("network unreachable")
urllib.request.urlopen = no_network
r = student.post("/chat/send", data={"question": "Привет", "conversation_id": cid}, follow_redirects=True).get_data(as_text=True)
urllib.request.urlopen = real_open; del os.environ["ANTHROPIC_API_KEY"]
check("US17 Claude API mode: a network error becomes the same warning (no crash, nothing saved)",
      "нет связи с AI-сервисом" in r and one("SELECT COUNT(*) FROM chat_message WHERE text='Привет'")[0] == 0)

# ---------------- US18 ----------------
ctx = ctx_of(me)
check("US18 The context holds the student's real goals, weak topics and quiz scores",
      ctx["goals"].startswith("Pass the Data Structures final") and [t["name"] for t in ctx["weak"]][:1] == ["Recursion"]
      and {t["name"]: t["percent"] for t in ctx["topics"]}.get("Recursion") == 25)
ans, _, _ = ask(student, "На чём мне сосредоточиться?")
check("US18 Without being told, the assistant names the student's actual weakest topic (Recursion 25%)",
      "Recursion" in ans and "25%" in ans)
quiz = sqlite3.connect(webapp.DB); quiz.row_factory = sqlite3.Row
qs = quiz.execute("SELECT id, correct FROM quiz_question WHERE quiz_id=1").fetchall(); quiz.close()
page = student.get("/quiz/1").get_data(as_text=True); token = re.search(r'name="token" value="([^"]+)"', page).group(1)
student.post("/quiz/1", data={"token": token, **{f"ans_{x['id']}": x["correct"] for x in qs}})
ctx2 = ctx_of(me); ans, _, _ = ask(student, "На чём мне сосредоточиться?")
check("US18 After a new 100% quiz on Recursion the context is fresh: Recursion is mastered, not the weakest any more",
      {t["name"]: t["mastered"] for t in ctx2["topics"]}["Recursion"] and "Recursion" not in [t["name"] for t in ctx2["weak"]]
      and "самая слабая тема — Recursion" not in ans)
a_id = uid("aruzhan.demo@sdu.edu.kz"); ctx_a = ctx_of(a_id)
topics_a = {t["name"]: t["percent"] for t in ctx_a["topics"]}
check("US18 One student's context never contains another student's goals or topics",
      ctx_a["goals"] == "Get ready for midterm" and ctx2["goals"] not in str({k: v for k, v in ctx_a.items() if k != "others"})
      and topics_a.get("Recursion") == 50 and "Sorting" in {t["name"] for t in ctx2["topics"]}
      # Sorting is the demo student's difficult topic; Aruzhan sees it only as a topic of her enrolled course: not difficult, no score
      and all(not t["difficult"] and t["percent"] is None for t in ctx_a["topics"] if t["name"] == "Sorting"))
orig_ctx = webapp.build_context
def broken_ctx(u): raise sqlite3.OperationalError("disk I/O error")
webapp.build_context = broken_ctx
r1 = student.get("/chat").get_data(as_text=True)
r2 = student.post("/chat/send", data={"question": "Как мой прогресс?"}, follow_redirects=True).get_data(as_text=True)
webapp.build_context = orig_ctx
check("US18 Context loading failure: the student is warned and no answer is invented",
      "Не удалось загрузить ваш профиль" in r1 and "Не удалось загрузить ваш профиль" in r2
      and one("SELECT COUNT(*) FROM chat_message WHERE text='Как мой прогресс?' AND created_at>=?", time.strftime("%Y-%m-%dT%H:%M"))[0] <= 1)
t0 = time.perf_counter(); ctx_of(me); dt = time.perf_counter() - t0
check(f"US18 (Deferred) Building the context takes under 5 seconds ({dt*1000:.0f} ms)", dt < 5)

# ---------------- US19 ----------------
before = one("SELECT COUNT(*) FROM chat_message WHERE conversation_id=?", cid)[0]
ask(student, "Какой квиз пройти?", cid)
check("US19 Each turn is saved: the question and the answer, with the owner and a timestamp",
      one("SELECT COUNT(*) FROM chat_message WHERE conversation_id=?", cid)[0] == before + 2
      and one("SELECT COUNT(*) FROM chat_message WHERE conversation_id=? AND (user_id<>? OR created_at IS NULL)", cid, me)[0] == 0)
fresh = login("student.demo@sdu.edu.kz")             # a new session = the old one has ended
page = fresh.get("/chat").get_data(as_text=True)
check("US19 Given an earlier conversation, When the student opens the assistant again, Then it is shown",
      '<div class="bubble">Что почитать по рекурсии?</div>' in page and f'class="conv on" href="/chat?c={cid}"' in page)
con = sqlite3.connect(webapp.DB)
order = [r[0] for r in con.execute("SELECT c.id FROM chat_conversation c WHERE user_id=? ORDER BY updated_at DESC, (SELECT MAX(m.id) FROM chat_message m WHERE m.conversation_id=c.id) DESC", (me,))]
con.close()
listed = [int(x) for x in re.findall(r'class="conv[^"]*" href="/chat\?c=(\d+)"', page)]
check(f"US19 History lists every conversation, most recent first ({len(order)} conversations)", listed == order and len(order) >= 3)
aruzhan = login("aruzhan.demo@sdu.edu.kz")
r = aruzhan.get(f"/chat?c={cid}", follow_redirects=True).get_data(as_text=True)
r_send = aruzhan.post("/chat/send", data={"question": "hi", "conversation_id": cid}, follow_redirects=True).get_data(as_text=True)
check("US19 Another student cannot open or write into someone else's conversation",
      "Чат не найден" in r and "Что почитать по рекурсии?" not in html.unescape(r) and "Чат не найден" in r_send
      and one("SELECT COUNT(*) FROM chat_message WHERE conversation_id=? AND user_id=?", cid, a_id)[0] == 0
      and f'href="/chat?c={cid}"' not in aruzhan.get("/chat").get_data(as_text=True))
orig_db = webapp.db
class Broken:
    def __init__(s, real): s.real = real
    def execute(s, sql, *a):
        if sql.lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE")): raise sqlite3.OperationalError("disk I/O error")
        return s.real.execute(sql, *a)
    def executemany(s, sql, *a): raise sqlite3.OperationalError("disk I/O error")
    def __getattr__(s, k): return getattr(s.real, k)
n1 = one("SELECT COUNT(*) FROM chat_message")[0]; c1 = one("SELECT COUNT(*) FROM chat_conversation")[0]
webapp.db = lambda: Broken(orig_db())
r = student.post("/chat/send", data={"question": "Как мой прогресс?"}, follow_redirects=True).get_data(as_text=True)
webapp.db = orig_db
check("US19 Save failure: the student is warned and no half-saved conversation is left",
      "Разговор не сохранён" in r and one("SELECT COUNT(*) FROM chat_message")[0] == n1 and one("SELECT COUNT(*) FROM chat_conversation")[0] == c1)
t0 = time.perf_counter(); fresh.get("/chat"); dt = time.perf_counter() - t0
check(f"US19 (Deferred) History page loads in under 5 seconds ({dt*1000:.0f} ms)", dt < 5)

# ---------------- languages ----------------
student.get("/lang/en"); ans_en, _, _ = ask(student, "What should I focus on?")
student.get("/lang/kk"); ans_kk, _, _ = ask(student, "Қай тақырыпқа көңіл бөлуім керек?"); student.get("/lang/ru")
check("Shared: the assistant answers in the chosen interface language (EN, KZ)",
      "Your weakest topic" in ans_en and "ең әлсіз тақырыбыңыз" in ans_kk)

print(f"\n{sum(ok for _, ok in results)} of {len(results)} checks pass")
shutil.rmtree(tmp)
