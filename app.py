import os, sqlite3, secrets, math, time, shutil, uuid, logging
from datetime import datetime, date, timedelta
from functools import wraps
from flask import Flask, g, render_template, render_template_string, request, redirect, url_for, session, flash, send_from_directory, has_request_context
from i18n import TR, LANGS
import assistant
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from werkzeug.exceptions import HTTPException

BASE = os.path.dirname(os.path.abspath(__file__))

def load_env_file(path):
    """Reads KEY=VALUE lines from .env (e.g. GROQ_API_KEY) so keys don't have to be typed before every start.
    Variables already set in the environment win. The .env file is in .gitignore - never commit it."""
    if not os.path.exists(path): return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line: continue
        k, v = line.split("=", 1); k = k.strip(); v = v.strip().strip('"').strip("'")
        if k and k not in os.environ: os.environ[k] = v
load_env_file(os.path.join(BASE, ".env"))
# ---- Sprint 7 (US21): all data lives in DATA_DIR. Locally it is the project folder; on the server it is a
# persistent disk (for example /var/data), so the database and uploaded files survive restarts and redeploys.
DATA_DIR = os.environ.get("DATA_DIR", BASE)
DB = os.path.join(DATA_DIR, "app.db")
UPLOADS = os.path.join(DATA_DIR, "uploads")
SEED_DB = os.path.join(BASE, "app.db")      # demo database shipped with the code: copied to an EMPTY data disk once
LEVELS = ["Beginner", "Intermediate", "Advanced"]
DEFAULT_LANG = os.environ.get("DEFAULT_LANG", "en")   # interface language until the user picks one (RU / EN / KZ switch)

# ---- Sprint 2 settings (US5-US7) ----
LETTERS = "ABCD"            # answer options of a quiz question
MAX_Q, MIN_Q = 5, 3         # US5: questions per quiz form / minimum questions to save a quiz
LOW, HIGH = 50, 80          # US7: score < 50% -> Beginner, 50-79% -> Intermediate, >= 80% -> Advanced
ADAPT_WINDOW = 1            # US7: how many latest quiz attempts per topic are averaged (1 = only the latest)
# ---- Sprint 3 settings (US8-US10) ----
NOTIF_TYPES = {   # US10: notification type -> (title, description). A type with no saved preference is ON by default.
    "new_material": ("Новые материалы", "Когда преподаватель публикует материал по одной из ваших сложных тем"),
    "new_quiz": ("Новые квизы", "Когда преподаватель создаёт квиз по одной из ваших сложных тем"),
}
STRUGGLE_BELOW = LOW        # US8: average score below this % -> topic is marked "needs attention"
DB_ERROR = "Нет соединения с базой данных. Данные не сохранены, попробуйте ещё раз позже."
# ---- Sprint 4 settings (US11, US13) ----
MIN_PER_COURSE = 120                 # US11: weekly study time per active course (minutes)
MIN_BUDGET, MAX_BUDGET = 120, 480    # US11: a realistic week is between 2 and 8 hours
STUDY_DAYS = 5                       # US11: tasks are placed Mon-Fri; Sat/Sun stay free as a buffer (US12 moves tasks there)
TASK_MIN = {"Beginner": 30, "Intermediate": 45, "Advanced": 60, "quiz": 15, "review": 20}   # minutes per task
MATS_PER_TOPIC = 2                   # US11: at most 2 materials per topic in one week
DAY_NAMES = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
COMMENT_MAX = 300                    # US13: max length of a feedback comment
NEUTRAL_RATING = 3.0                 # US13: an unrated material ranks like a 3-star one
# ---- Sprint 5 settings (US14-US16) ----
ROLES = {"student": "Student", "instructor": "Instructor", "admin": "Admin"}          # US15: roles an admin can assign
MAT_STATUS = {"pending": "На проверке", "approved": "Одобрен", "removed": "Удалён"}  # US14: moderation status of a material
FLAG_REASONS = {"outdated": "Устарел", "incorrect": "Содержит ошибки", "other": "Другое"}   # US16: why a material is flagged
FLAG_COMMENT_MAX = 300               # US16: max length of the flag explanation
DEACTIVATED = "Ваш аккаунт деактивирован администратором. Обратитесь к администратору платформы."
ADMIN_DEFAULT = ("System Admin", "admin@sdu.edu.kz", "admin123")   # created once if the database has no admin
# ---- Profile 2.0 (after Sprint 7): photo, about me, study info, contacts ----
PROFILE_EXTRA = ("photo", "bio", "faculty", "specialty", "study_year", "group_name", "telegram", "github", "linkedin")
FACULTIES = ["Engineering and Natural Sciences", "Business School", "Law and Social Sciences", "Education and Humanities"]
BIO_MAX = 400
PHOTO_MAX = 5 * 1024 * 1024
PHOTO_TYPES = {b"\x89PNG": "png", b"\xff\xd8\xff": "jpg", b"RIFF": "webp"}   # checked by the file's first bytes, not by its name

app = Flask(__name__)
# US21: the secret comes from the environment on the server (sessions stay valid across restarts);
# the fixed demo value is only a local fallback.
app.secret_key = os.environ.get("SECRET_KEY", "sprint1-demo-secret")
app.config.update(
    MAX_CONTENT_LENGTH=int(os.environ.get("MAX_UPLOAD_MB", "20")) * 1024 * 1024,   # US20 B12: upload size limit
    SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "0") == "1")      # 1 behind HTTPS on the server
log = logging.getLogger("learning-support")
APP_VERSION = "1.0.0 (Sprint 7)"

def code_fingerprint():
    """US21: a short hash of the code (Python files, templates, styles). /healthz shows it, and verify_deploy.py compares it
    with the local, tested copy - so the team can prove that the server runs exactly the tested version."""
    import hashlib
    h = hashlib.sha256(); files = sorted(f for f in os.listdir(BASE) if f.endswith(".py") and not f.startswith(("test_", "verify_", "check_")))
    for sub in ("templates", "static"):
        files += sorted(os.path.join(sub, f) for f in os.listdir(os.path.join(BASE, sub)))
    for f in files:
        h.update(f.replace(os.sep, "/").encode()); h.update(open(os.path.join(BASE, f), "rb").read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]
CODE_HASH = code_fingerprint()

# ---------- Interface language: ru (default) / en / kk ----------
def _(text, **kw):
    """Translate an interface string into the language chosen in the session (keys = source strings, see i18n.py).
    A string without a translation is shown as it is. Data (topic names, material titles, quiz questions) is not translated."""
    lang = session.get("lang", DEFAULT_LANG) if has_request_context() else DEFAULT_LANG
    out = TR.get(lang, {}).get(text, text)
    return out.format(**kw) if kw else out
app.jinja_env.globals["_"] = _

def catalog_counts():
    """Live numbers for the sign-in page (courses / lessons / quizzes available to students)."""
    try:
        con = sqlite3.connect(DB)
        r = con.execute("""SELECT (SELECT COUNT(*) FROM course), (SELECT COUNT(*) FROM material WHERE status='approved'),
                           (SELECT COUNT(*) FROM quiz)""").fetchone(); con.close(); return r
    except sqlite3.Error:
        return (0, 0, 0)
app.jinja_env.globals["catalog_counts"] = catalog_counts

def clear_session():
    """Logout / deactivation: forget the user but keep the chosen language."""
    lang = session.get("lang"); session.clear()
    if lang: session["lang"] = lang

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, full_name TEXT, email TEXT UNIQUE, password_hash TEXT, role TEXT);
CREATE TABLE IF NOT EXISTS course(id INTEGER PRIMARY KEY, title TEXT, code TEXT);
CREATE TABLE IF NOT EXISTS topic(id INTEGER PRIMARY KEY, course_id INTEGER REFERENCES course(id), name TEXT);
CREATE TABLE IF NOT EXISTS student_profile(id INTEGER PRIMARY KEY, user_id INTEGER UNIQUE REFERENCES users(id), student_id_no TEXT, phone TEXT, learning_goals TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS profile_course(profile_id INTEGER, course_id INTEGER);
CREATE TABLE IF NOT EXISTS profile_topic(profile_id INTEGER, topic_id INTEGER);
CREATE TABLE IF NOT EXISTS material(id INTEGER PRIMARY KEY, title TEXT, file_path TEXT, topic_id INTEGER REFERENCES topic(id), difficulty TEXT, uploaded_by INTEGER REFERENCES users(id));
CREATE TABLE IF NOT EXISTS material_progress(user_id INTEGER, material_id INTEGER, status TEXT, completed_at TEXT, PRIMARY KEY(user_id, material_id));
-- Sprint 2 tables (US5, US6, US7)
CREATE TABLE IF NOT EXISTS quiz(id INTEGER PRIMARY KEY, title TEXT, topic_id INTEGER REFERENCES topic(id), created_by INTEGER REFERENCES users(id), created_at TEXT);
CREATE TABLE IF NOT EXISTS quiz_question(id INTEGER PRIMARY KEY, quiz_id INTEGER REFERENCES quiz(id), text TEXT, option_a TEXT, option_b TEXT, option_c TEXT, option_d TEXT, correct TEXT);
CREATE TABLE IF NOT EXISTS quiz_result(id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), quiz_id INTEGER REFERENCES quiz(id), topic_id INTEGER REFERENCES topic(id), score INTEGER, total INTEGER, percent INTEGER, taken_at TEXT);
CREATE TABLE IF NOT EXISTS quiz_answer(result_id INTEGER REFERENCES quiz_result(id), question_id INTEGER REFERENCES quiz_question(id), chosen TEXT, is_correct INTEGER, PRIMARY KEY(result_id, question_id));
-- Sprint 3 tables (US9, US10)
CREATE TABLE IF NOT EXISTS notification(id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), type TEXT, material_id INTEGER REFERENCES material(id), quiz_id INTEGER REFERENCES quiz(id), message TEXT, created_at TEXT, is_read INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS notification_preference(user_id INTEGER REFERENCES users(id), type TEXT, enabled INTEGER, PRIMARY KEY(user_id, type));
-- Sprint 4 tables (US11, US13)
CREATE TABLE IF NOT EXISTS study_plan(id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), week_start TEXT, created_at TEXT, budget_min INTEGER, gen_ms INTEGER, UNIQUE(user_id, week_start));
CREATE TABLE IF NOT EXISTS study_plan_task(id INTEGER PRIMARY KEY, plan_id INTEGER REFERENCES study_plan(id), day INTEGER, position INTEGER, topic_id INTEGER REFERENCES topic(id), kind TEXT, material_id INTEGER REFERENCES material(id), quiz_id INTEGER REFERENCES quiz(id), title TEXT, minutes INTEGER, priority INTEGER, status TEXT DEFAULT 'pending');
CREATE TABLE IF NOT EXISTS material_rating(user_id INTEGER REFERENCES users(id), material_id INTEGER REFERENCES material(id), stars INTEGER CHECK(stars BETWEEN 1 AND 5), comment TEXT, created_at TEXT, updated_at TEXT, PRIMARY KEY(user_id, material_id));
-- Sprint 5 tables (US16). US14/US15 add columns to material/users in init_db (migration).
CREATE TABLE IF NOT EXISTS material_flag(id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), material_id INTEGER REFERENCES material(id), reason TEXT, comment TEXT, status TEXT DEFAULT 'open', created_at TEXT, resolved_at TEXT, resolved_by INTEGER REFERENCES users(id));
-- US16 constraint: only ONE active (open) flag per student per material; closed flags stay as history
CREATE UNIQUE INDEX IF NOT EXISTS one_open_flag ON material_flag(user_id, material_id) WHERE status='open';
-- Sprint 6 tables (US19): one conversation = many messages; every row carries the owner's user_id and a timestamp
CREATE TABLE IF NOT EXISTS chat_conversation(id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), title TEXT, created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS chat_message(id INTEGER PRIMARY KEY, conversation_id INTEGER REFERENCES chat_conversation(id), user_id INTEGER REFERENCES users(id), role TEXT CHECK(role IN ('user','assistant')), text TEXT, created_at TEXT);
CREATE INDEX IF NOT EXISTS chat_by_user ON chat_conversation(user_id, updated_at);
"""

# Demo quizzes (created once, so the Sprint 2 demo works right after the first start)
DEMO_QUIZZES = [
    ("Recursion", "Recursion basics quiz", [
        ("What is a base case in recursion?", "The first call of the function", "A condition that stops the recursion", "The largest possible input", "A loop counter", "B"),
        ("What happens if a recursive function has no base case?", "It returns 0", "It runs exactly once", "It recurses until the stack overflows", "The compiler adds one automatically", "C"),
        ("If factorial(n) = n * factorial(n-1) and factorial(0) = 1, what is factorial(4)?", "10", "24", "16", "12", "B"),
        ("Which structure keeps track of active recursive calls?", "Queue", "Heap", "Call stack", "Hash table", "C")]),
    ("Trees", "Binary trees quiz", [
        ("How many children can a node of a binary tree have at most?", "1", "2", "3", "Unlimited", "B"),
        ("Which traversal visits left subtree, then root, then right subtree?", "Preorder", "Postorder", "Inorder", "Level-order", "C"),
        ("How is the top node of a tree called?", "Leaf", "Root", "Parent", "Branch", "B")]),
    ("SQL Joins", "SQL JOIN quiz", [
        ("Which JOIN returns only rows that have a match in both tables?", "LEFT JOIN", "INNER JOIN", "FULL OUTER JOIN", "CROSS JOIN", "B"),
        ("What does LEFT JOIN return?", "Only matching rows", "All rows of the left table plus matching rows of the right table", "All rows of the right table", "Only rows without a match", "B"),
        ("Which keyword sets the join condition?", "WHERE only", "GROUP BY", "ON", "HAVING", "C")]),
]

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(_):
    d = g.pop("db", None)
    if d: d.close()

def q(sql, args=(), one=False):
    cur = db().execute(sql, args)
    rows = cur.fetchall()
    return (rows[0] if rows else None) if one else rows

def run(sql, args=()):
    cur = db().execute(sql, args); db().commit(); return cur.lastrowid

def init_db():
    con = sqlite3.connect(DB); con.executescript(SCHEMA)
    # migration: add columns if an older app.db already exists without them
    cols = {r[1] for r in con.execute("PRAGMA table_info(student_profile)")}
    for col in ("student_id_no", "phone") + PROFILE_EXTRA:      # Profile 2.0 adds photo, bio, faculty, contacts ...
        if col not in cols:
            con.execute(f"ALTER TABLE student_profile ADD COLUMN {col} TEXT")
    # Sprint 5 migration. Materials that existed before moderation stay visible ('approved');
    # every NEW upload from the instructor page is saved as 'pending' explicitly (US14).
    mcols = {r[1] for r in con.execute("PRAGMA table_info(material)")}
    if "status" not in mcols: con.execute("ALTER TABLE material ADD COLUMN status TEXT NOT NULL DEFAULT 'approved'")
    if "reviewed_by" not in mcols: con.execute("ALTER TABLE material ADD COLUMN reviewed_by INTEGER")
    if "reviewed_at" not in mcols: con.execute("ALTER TABLE material ADD COLUMN reviewed_at TEXT")
    # Course catalog (10 IT courses): descriptions, lesson texts and links to free official courses
    for table, extra in (("course", ("description", "level", "provider", "provider_url")), ("topic", ("position",)),
                         ("material", ("content", "url", "source", "minutes"))):
        have = {r[1] for r in con.execute(f"PRAGMA table_info({table})")}
        for col in extra:
            if col not in have: con.execute(f"ALTER TABLE {table} ADD COLUMN {col} {'INTEGER' if col in ('position', 'minutes') else 'TEXT'}")
    ucols = {r[1] for r in con.execute("PRAGMA table_info(users)")}
    if "is_active" not in ucols: con.execute("ALTER TABLE users ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1")   # US15
    if not con.execute("SELECT 1 FROM users").fetchone():
        con.execute("INSERT INTO users(full_name,email,password_hash,role) VALUES(?,?,?,?)",
                    ("Instructor Demo", "teacher@sdu.edu.kz", generate_password_hash("teacher123"), "instructor"))
        con.executemany("INSERT INTO course(id,title,code) VALUES(?,?,?)",
                        [(1, "Programming Principles", "CSS 102"), (2, "Data Structures", "CSS 202"), (3, "Databases", "INF 301")])
        con.executemany("INSERT INTO topic(id,course_id,name) VALUES(?,?,?)",
                        [(1, 1, "Recursion"), (2, 1, "Loops"), (3, 2, "Trees"), (4, 2, "Sorting"), (5, 3, "SQL Joins"), (6, 3, "Normalization")])
        con.executemany("INSERT INTO material(title,file_path,topic_id,difficulty,uploaded_by) VALUES(?,?,?,?,1)",
                        [("Recursion Basics", "", 1, "Beginner"), ("Recursion: Advanced Problems", "", 1, "Advanced"),
                         ("Loops Explained", "", 2, "Beginner"), ("Binary Trees Intro", "", 3, "Beginner"),
                         ("Tree Traversal", "", 3, "Intermediate"), ("Sorting Algorithms", "", 4, "Intermediate"),
                         ("SQL JOIN Tutorial", "", 5, "Beginner"), ("Normal Forms", "", 6, "Intermediate")])
        con.commit()
    seed_demo_quizzes(con)
    if not con.execute("SELECT 1 FROM users WHERE role='admin'").fetchone():          # US14/US15 need one admin account
        name, email, pw = ADMIN_DEFAULT
        if not con.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
            con.execute("INSERT INTO users(full_name,email,password_hash,role,is_active) VALUES(?,?,?,'admin',1)",
                        (name, email, generate_password_hash(pw)))
    con.commit()
    con.close()

def seed_demo_quizzes(con):
    """Adds the demo quizzes once, only if the quiz table is empty and the topics/instructor exist."""
    if con.execute("SELECT 1 FROM quiz").fetchone(): return
    teacher = con.execute("SELECT id FROM users WHERE role='instructor' ORDER BY id").fetchone()
    if not teacher: return
    for topic_name, title, questions in DEMO_QUIZZES:
        t = con.execute("SELECT id FROM topic WHERE name=?", (topic_name,)).fetchone()
        if not t: continue
        qid = con.execute("INSERT INTO quiz(title,topic_id,created_by,created_at) VALUES(?,?,?,?)",
                          (title, t[0], teacher[0], datetime.now().isoformat(timespec="seconds"))).lastrowid
        con.executemany("INSERT INTO quiz_question(quiz_id,text,option_a,option_b,option_c,option_d,correct) VALUES(?,?,?,?,?,?,?)",
                        [(qid,) + x for x in questions])
    con.commit()

_ready = {"db": None}

def prepare_storage():
    """US21: create the data folders, put the demo database on an empty data disk, create/migrate tables.
    Runs once per database file on the first request, so it also works under gunicorn (no __main__ there)."""
    os.makedirs(UPLOADS, exist_ok=True)
    if not os.path.exists(DB) and os.path.abspath(DB) != os.path.abspath(SEED_DB) and os.path.exists(SEED_DB):
        os.makedirs(os.path.dirname(DB), exist_ok=True); shutil.copy(SEED_DB, DB)
        log.warning("Empty data disk: demo database copied to %s", DB)
    init_db(); _ready["db"] = DB

@app.before_request
def ensure_storage():
    if _ready["db"] != DB:
        try:
            prepare_storage()
        except (sqlite3.Error, OSError) as e:      # US21: the team is warned in the server log, the user sees a clear page
            log.error("Database is not available: %s", e)
            return render_template_string(DB_DOWN_PAGE, msg=_(DB_ERROR)), 503

DB_DOWN_PAGE = ('{% extends "base.html" %}{% block body %}<div class="card"><b>{{ _("Ошибка соединения с базой данных") }}</b>'
                '<p>{{ msg }}</p><a class="btn" href="/">{{ _("На главную") }}</a></div>{% endblock %}')

@app.route("/healthz")
def healthz():
    """US21: the hosting platform calls this every few seconds. 200 = app and database are fine, 503 = alert the team."""
    try:
        con = sqlite3.connect(DB); n = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        mats = con.execute("SELECT COUNT(*) FROM material").fetchone()[0]; con.close()
        return {"status": "ok", "version": APP_VERSION, "code": CODE_HASH, "users": n, "materials": mats,
                "uploads_dir": os.path.isdir(UPLOADS) and os.access(UPLOADS, os.W_OK)}, 200
    except (sqlite3.Error, OSError) as e:
        log.error("Health check failed: %s", e)
        return {"status": "error", "version": APP_VERSION, "error": "database unavailable"}, 503

@app.errorhandler(sqlite3.Error)
def db_down(e):
    """Any database failure -> a clear warning page instead of a crash (requirement of US5-US7)."""
    log.error("Database error: %s", e)
    return render_template_string(DB_DOWN_PAGE, msg=_(DB_ERROR)), 503

ERROR_TEXT = {404: "Страница не найдена", 405: "Это действие нельзя выполнить так", 413: "Файл слишком большой (максимум {n} МБ)"}

@app.errorhandler(HTTPException)
def http_error(e):
    """US20 B7: friendly, translated error pages instead of the default English Werkzeug page."""
    if e.code not in ERROR_TEXT: return e
    if e.code == 413 and request.endpoint == "instructor" and "uid" in session:
        flash(_(ERROR_TEXT[413], n=app.config["MAX_CONTENT_LENGTH"] // 1048576)); return redirect(url_for("instructor"))
    return render_template_string('{% extends "base.html" %}{% block body %}<div class="card empty-page"><div class="score">{{ code }}</div>'
                                  '<h2>{{ msg }}</h2><a class="btn" href="/">{{ _("На главную") }}</a></div>{% endblock %}',
                                  code=e.code, msg=_(ERROR_TEXT[e.code], n=app.config["MAX_CONTENT_LENGTH"] // 1048576)), e.code

def login_required(role=None):
    def deco(f):
        @wraps(f)
        def w(*a, **k):
            if "uid" not in session: return redirect(url_for("login"))
            if role and session["role"] != role:
                flash(_("Нет доступа к этой странице")); return redirect(url_for("home"))
            return f(*a, **k)
        return w
    return deco

@app.before_request
def refresh_session():
    """US15: role and active status are read from the database on EVERY request, so an admin's change
    applies on the user's very next action (no need to log out). Deactivated -> logged out at once."""
    if "uid" not in session or request.endpoint == "static": return
    u = q("SELECT role, is_active FROM users WHERE id=?", (session["uid"],), one=True)
    if not u or not u["is_active"]:
        clear_session(); flash(_(DEACTIVATED)); return redirect(url_for("login"))
    if u["role"] != session.get("role"):
        session["role"] = u["role"]; flash(_("Администратор изменил вашу роль: теперь вы {role}", role=_(ROLES.get(u['role'], u['role']))))
        if request.endpoint != "home": return redirect(url_for("home"))

HOME = {"student": "dashboard", "instructor": "instructor", "admin": "admin_materials"}

@app.route("/")
def home():
    if "uid" not in session: return redirect(url_for("login"))
    return redirect(url_for(HOME.get(session["role"], "login")))

@app.route("/register", methods=["GET", "POST"])
def register():
    if "uid" in session: return redirect(url_for(HOME.get(session["role"], "dashboard")))   # already signed in -> own home page, not the form
    if request.method == "POST":
        f = request.form   # US20 B3/B4: trimmed name, e-mail stored in lower case, missing fields are not a crash
        name = f.get("full_name", "").strip(); email = norm_email(f.get("email")); pw = f.get("password", "")
        if not name or not email or len(pw) < 4:
            flash(_("Заполните все поля (пароль от 4 символов)"))
        elif "@" not in email or "." not in email.split("@")[-1]:
            flash(_("Введите корректный email"))
        elif q("SELECT 1 FROM users WHERE lower(email)=?", (email,), one=True):
            flash(_("Такой email уже зарегистрирован"))
        else:
            run("INSERT INTO users(full_name,email,password_hash,role) VALUES(?,?,?,'student')",
                (name, email, generate_password_hash(pw)))
            flash(_("Регистрация успешна, войдите")); return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if "uid" in session and request.method == "GET": return redirect(url_for(HOME.get(session["role"], "dashboard")))   # already signed in
    if request.method == "POST":
        pw = request.form.get("password", "")
        u = q("SELECT * FROM users WHERE lower(email)=?", (norm_email(request.form.get("email")),), one=True)   # US20 B3
        if u and check_password_hash(u["password_hash"], pw) and not u["is_active"]:
            flash(_(DEACTIVATED)); return render_template("login.html")       # US15: deactivated accounts cannot log in
        if u and check_password_hash(u["password_hash"], pw):
            session.update(uid=u["id"], role=u["role"], name=u["full_name"])
            return redirect(url_for("profile") if u["role"] == "student" and not get_profile(u["id"]) else url_for("home"))
        flash(_("Неверный email или пароль"))
    return render_template("login.html")

@app.route("/forgot")
def forgot():
    """No e-mail server in the course project: the admin resets the password and gives the student a temporary one."""
    if "uid" in session: return redirect(url_for(HOME.get(session["role"], "dashboard")))
    return render_template("forgot.html")

@app.route("/logout")
def logout():
    clear_session(); return redirect(url_for("login"))

@app.route("/lang/<code>")
def set_lang(code):
    if code in LANGS: session["lang"] = code
    return redirect(request.referrer or url_for("home"))

@app.context_processor
def inject_lang():
    return {"lang": session.get("lang", DEFAULT_LANG), "langs": LANGS}

def norm_email(e):
    return (e or "").strip().lower()

def get_profile(uid):
    return q("SELECT * FROM student_profile WHERE user_id=?", (uid,), one=True)

# ---------- US1: Create Student Profile ----------
@app.route("/profile", methods=["GET", "POST"])
@login_required("student")
def profile():
    uid = session["uid"]; p = get_profile(uid); u = q("SELECT * FROM users WHERE id=?", (uid,), one=True)
    if request.method == "POST":
        f = request.form
        full_name = f.get("full_name", "").strip(); email = norm_email(f.get("email"))
        student_id_no = f.get("student_id_no", "").strip(); phone = f.get("phone", "").strip()
        goals = f.get("learning_goals", "").strip()
        extra, extra_errors = clean_extra(f, p)
        # US20 B11: only ids that really exist are saved (a forged form cannot add unknown courses/topics)
        valid_c = {str(r[0]) for r in q("SELECT id FROM course")}; valid_t = {str(r[0]) for r in q("SELECT id FROM topic")}
        courses = sorted({c for c in f.getlist("courses") if c in valid_c}); topics = sorted({t for t in f.getlist("topics") if t in valid_t})
        # US1 QA "Missing required field": goals, at least one course and one difficult topic are required.
        # Nothing is saved and the form keeps what the student typed.
        errors = []
        if not full_name or not email: errors.append(_("Укажите имя и email"))
        if not goals: errors.append(_("Укажите цели обучения"))
        if not courses: errors.append(_("Выберите хотя бы один текущий курс"))
        if not topics: errors.append(_("Отметьте хотя бы одну сложную тему"))
        errors += extra_errors
        if not errors and q("SELECT 1 FROM users WHERE lower(email)=? AND id!=?", (email, uid), one=True):
            errors.append(_("Этот email уже используется другим аккаунтом"))
        if errors:
            for e in errors: flash(e)
            return render_template("profile_edit.html", u={"full_name": full_name, "email": email}, faculties=FACULTIES, bio_max=BIO_MAX,
                                   p=dict(extra, student_id_no=student_id_no, phone=phone, learning_goals=goals, photo=p["photo"] if p else None),
                                   courses=q("SELECT * FROM course"), sc={int(c) for c in courses}, st={int(t) for t in topics},
                                   topics=q("SELECT t.*, c.code FROM topic t JOIN course c ON c.id=t.course_id"))
        try:   # US20 B10: the whole profile is saved in ONE transaction - never half a profile
            d = db()
            d.execute("UPDATE users SET full_name=?, email=? WHERE id=?", (full_name, email, uid))
            if not p:
                pid = d.execute("INSERT INTO student_profile(user_id,created_at) VALUES(?,?)", (uid, datetime.now().isoformat(timespec="seconds"))).lastrowid
            else: pid = p["id"]
            cols = ["student_id_no", "phone", "learning_goals"] + [k for k in PROFILE_EXTRA if k != "photo"]
            vals = [student_id_no, phone, goals] + [extra[k] for k in PROFILE_EXTRA if k != "photo"]
            d.execute(f"UPDATE student_profile SET {', '.join(c + '=?' for c in cols)} WHERE id=?", vals + [pid])
            d.execute("DELETE FROM profile_course WHERE profile_id=?", (pid,)); d.execute("DELETE FROM profile_topic WHERE profile_id=?", (pid,))
            d.executemany("INSERT INTO profile_course VALUES(?,?)", [(pid, int(c)) for c in courses])
            d.executemany("INSERT INTO profile_topic VALUES(?,?)", [(pid, int(t)) for t in topics])
            d.commit()
        except sqlite3.Error:
            db().rollback(); flash(_("Профиль не сохранён.") + " " + _(DB_ERROR)); return redirect(url_for("profile"))
        session["name"] = full_name
        flash(_("Профиль сохранён")); return redirect(url_for("dashboard"))
    sc = {r[0] for r in q("SELECT course_id FROM profile_course WHERE profile_id=?", (p["id"],))} if p else set()
    st = {r[0] for r in q("SELECT topic_id FROM profile_topic WHERE profile_id=?", (p["id"],))} if p else set()
    if p and not request.args.get("edit"):          # a filled profile opens as a profile page; the form is behind "Edit"
        return render_template("profile.html", p=p, u=u, stats=profile_stats(uid), badges=badges(uid, p),
                               courses=q("SELECT c.* FROM course c JOIN profile_course pc ON pc.course_id=c.id WHERE pc.profile_id=? ORDER BY c.code", (p["id"],)),
                               weak=adaptive_summary(uid), completeness=completeness(p))
    return render_template("profile_edit.html", p=p, u=u, courses=q("SELECT * FROM course"), faculties=FACULTIES, bio_max=BIO_MAX,
                           topics=q("SELECT t.*, c.code FROM topic t JOIN course c ON c.id=t.course_id"), sc=sc, st=st)

def clean_extra(f, p):
    """Profile 2.0 fields: trimmed, length-limited; contacts are stored as a handle / profile URL only (no javascript: links)."""
    import re as _re
    e = {k: f.get(k, "").strip() for k in PROFILE_EXTRA if k != "photo"}; errors = []
    if len(e["bio"]) > BIO_MAX: errors.append(_("«О себе» слишком длинное (максимум {n} символов)", n=BIO_MAX))
    if e["faculty"] and e["faculty"] not in FACULTIES: e["faculty"] = ""
    if e["study_year"] not in ("", "1", "2", "3", "4", "5", "6"): e["study_year"] = ""
    for k in ("specialty", "group_name"): e[k] = e[k][:60]
    tg = e["telegram"].removeprefix("https://t.me/").removeprefix("t.me/").lstrip("@")
    if tg and not _re.fullmatch(r"[A-Za-z0-9_]{5,32}", tg): errors.append(_("Telegram: укажите имя пользователя, например @sdu_student"))
    e["telegram"] = tg
    gh = e["github"].removeprefix("https://").removeprefix("http://").removeprefix("github.com/").strip("/")
    if gh and not _re.fullmatch(r"[A-Za-z0-9-]{1,39}", gh): errors.append(_("GitHub: укажите имя пользователя или ссылку github.com/имя"))
    e["github"] = gh
    li = e["linkedin"]
    if li:
        m = _re.fullmatch(r"(?:https?://)?(?:[a-z]{2,3}\.)?linkedin\.com/in/([A-Za-z0-9_%-]{3,100})/?", li)
        if m: e["linkedin"] = m.group(1)
        elif _re.fullmatch(r"[A-Za-z0-9_-]{3,100}", li): e["linkedin"] = li
        else: errors.append(_("LinkedIn: укажите ссылку вида linkedin.com/in/имя"))
    return e, errors

def profile_stats(uid):
    """Numbers shown on the profile page; all read live from the student's own rows."""
    r = q("SELECT COUNT(*) n, ROUND(AVG(percent)) avg, MAX(percent) best FROM quiz_result WHERE user_id=?", (uid,), one=True)
    lv = topic_levels(uid)
    return {"quizzes": r["n"], "avg": int(r["avg"]) if r["avg"] is not None else None, "best": r["best"],
            "done": q("SELECT COUNT(*) FROM material_progress mp JOIN material m ON m.id=mp.material_id WHERE mp.user_id=? AND mp.status='completed' AND m.status='approved'", (uid,), one=True)[0],
            "mastered": sum(1 for t in lv.values() if t["percent"] >= HIGH),
            "ratings": q("SELECT COUNT(*) FROM material_rating WHERE user_id=?", (uid,), one=True)[0],
            "questions": q("SELECT COUNT(*) FROM chat_message WHERE user_id=? AND role='user'", (uid,), one=True)[0],
            "plans": q("SELECT COUNT(*) FROM study_plan WHERE user_id=?", (uid,), one=True)[0]}

BADGES = [  # (key, icon, title, how to earn, rule on the stats)
    ("first_quiz", "🎯", "Первый квиз", "Пройдите любой квиз", lambda s, p: s["quizzes"] >= 1),
    ("mastered", "🏆", "Тема освоена", "Наберите 80% или больше в квизе", lambda s, p: s["mastered"] >= 1),
    ("perfect", "💯", "Без ошибок", "Пройдите квиз на 100%", lambda s, p: (s["best"] or 0) == 100),
    ("reader", "📚", "Читатель", "Завершите 3 материала", lambda s, p: s["done"] >= 3),
    ("planner", "🗓️", "Планировщик", "Составьте недельный план", lambda s, p: s["plans"] >= 1),
    ("critic", "⭐", "Критик", "Оцените 3 материала", lambda s, p: s["ratings"] >= 3),
    ("curious", "💬", "Любознательный", "Задайте ассистенту 5 вопросов", lambda s, p: s["questions"] >= 5),
    ("complete", "✅", "Профиль заполнен", "Добавьте фото, «О себе» и факультет", lambda s, p: bool(p["photo"] and p["bio"] and p["faculty"])),
]

def badges(uid, p):
    s = profile_stats(uid)
    return [{"icon": i, "title": t, "how": h, "earned": rule(s, p)} for _k, i, t, h, rule in BADGES]

def completeness(p):
    keys = ["photo", "bio", "faculty", "specialty", "study_year", "group_name", "student_id_no", "learning_goals"]
    return round(100 * sum(1 for k in keys if p[k]) / len(keys))

@app.route("/profile/photo", methods=["POST"])
@login_required("student")
def profile_photo():
    """Upload or remove the profile photo. Only real PNG / JPEG / WEBP images up to 5 MB; stored under a random name."""
    uid = session["uid"]; p = get_profile(uid)
    if not p:
        flash(_("Сначала заполните профиль")); return redirect(url_for("profile"))
    folder = os.path.join(UPLOADS, "avatars"); os.makedirs(folder, exist_ok=True)
    old = p["photo"]
    if request.form.get("remove"):
        new = None
    else:
        f = request.files.get("photo")
        data = f.read(PHOTO_MAX + 1) if f and f.filename else b""
        kind = next((ext for sig, ext in PHOTO_TYPES.items() if data.startswith(sig) and (sig != b"RIFF" or data[8:12] == b"WEBP")), None)
        if not data: flash(_("Выберите файл с фотографией")); return redirect(url_for("profile"))
        if len(data) > PHOTO_MAX: flash(_("Фото слишком большое (максимум 5 МБ)")); return redirect(url_for("profile"))
        if not kind: flash(_("Можно загрузить только изображение PNG, JPG или WEBP")); return redirect(url_for("profile"))
        new = f"{uid}_{uuid.uuid4().hex[:10]}.{kind}"
        with open(os.path.join(folder, new), "wb") as out: out.write(data)
    try:
        d = db(); d.execute("UPDATE student_profile SET photo=? WHERE id=?", (new, p["id"])); d.commit()
    except sqlite3.Error:
        db().rollback(); flash(_("Фото не сохранено.") + " " + _(DB_ERROR))
        if new: os.remove(os.path.join(folder, new))
        return redirect(url_for("profile"))
    if old and os.path.exists(os.path.join(folder, old)): os.remove(os.path.join(folder, old))
    flash(_("Фото удалено") if new is None else _("Фото профиля обновлено")); return redirect(url_for("profile"))

@app.route("/avatar/<name>")
@login_required()
def avatar(name):
    return send_from_directory(os.path.join(UPLOADS, "avatars"), secure_filename(name))

@app.context_processor
def inject_me():
    """Sidebar user block: name, role, photo (students) and initials."""
    if "uid" not in session: return {}
    name = session.get("name") or ""
    photo = None
    if session.get("role") == "student":
        try:
            r = q("SELECT photo FROM student_profile WHERE user_id=?", (session["uid"],), one=True); photo = r["photo"] if r else None
        except sqlite3.Error: pass
    return {"me_photo": photo, "me_initials": "".join(w[0] for w in name.split()[:2]).upper() or "?"}

# ---------- US2: Learning Progress Dashboard ----------
@app.route("/dashboard")
@login_required("student")
def dashboard():
    uid = session["uid"]; p = get_profile(uid); u = q("SELECT * FROM users WHERE id=?", (uid,), one=True)
    if not p: return redirect(url_for("profile"))
    courses = q("SELECT c.* FROM course c JOIN profile_course pc ON pc.course_id=c.id WHERE pc.profile_id=?", (p["id"],))
    weak = q("SELECT t.name FROM topic t JOIN profile_topic pt ON pt.topic_id=t.id WHERE pt.profile_id=?", (p["id"],))
    # US20 B17: since Sprint 5 the material table has its own `status` column (moderation). Selecting m.* plus an alias
    # also called `status` made every row read 'approved', so the dashboard always showed 0 completed materials.
    # The student's progress is now read under its own name and put into `status` explicitly.
    rows_ = q("""SELECT m.*, t.name topic, COALESCE(mp.status,'not_started') progress FROM material m JOIN topic t ON t.id=m.topic_id
                 LEFT JOIN material_progress mp ON mp.material_id=m.id AND mp.user_id=? WHERE m.status='approved' ORDER BY t.name""", (uid,))
    mats = [dict({k: r[k] for k in r.keys()}, status=r["progress"]) for r in rows_]
    done = [m for m in mats if m["status"] == "completed"]
    pct = round(100 * len(done) / len(mats)) if mats else 0
    results = q("""SELECT qr.*, qz.title, t.name topic FROM quiz_result qr JOIN quiz qz ON qz.id=qr.quiz_id
                   JOIN topic t ON t.id=qr.topic_id WHERE qr.user_id=? ORDER BY qr.id DESC LIMIT 5""", (uid,))
    return render_template("dashboard.html", p=p, u=u, courses=courses, weak=weak, mats=mats, done=done, pct=pct, results=results,
                           per_course=course_progress(courses, mats))

def course_progress(courses, mats):
    """US2: for every course of the student: completed / total approved materials, the % and the topics still to cover
    (a topic is covered when all its approved materials are completed). Built from live data on every page load."""
    topic_course = {r["id"]: r["course_id"] for r in q("SELECT id, course_id FROM topic")}
    out = []
    for c in courses:
        cm = [m for m in mats if topic_course.get(m["topic_id"]) == c["id"]]
        done = [m for m in cm if m["status"] == "completed"]
        left = sorted({m["topic"] for m in cm if m["status"] != "completed"})
        out.append({"code": c["code"], "title": c["title"], "done": len(done), "total": len(cm),
                    "pct": round(100 * len(done) / len(cm)) if cm else 0, "left": left})
    return out

@app.route("/status/<int:mid>/<status>")
@login_required("student")
def set_status(mid, status):
    # US20 B6: only for a real, approved material (hidden or unknown ids are ignored)
    if status in ("in_progress", "completed", "not_started") and q("SELECT 1 FROM material WHERE id=? AND status='approved'", (mid,), one=True):
        run("INSERT OR REPLACE INTO material_progress VALUES(?,?,?,?)", (session["uid"], mid, status, datetime.now().isoformat(timespec="seconds") if status == "completed" else None))
    return redirect(request.referrer or url_for("dashboard"))

# ---------- US9 / US10: notification trigger ----------
def notify(d, topic_id, ntype, material_id, quiz_id, message):
    """Creates a notification for every student who has `topic_id` as a difficult topic AND has not switched
    this notification type off (US10: no saved preference = ON). Runs on the caller's connection, the caller commits."""
    rows = d.execute("""SELECT DISTINCT sp.user_id FROM profile_topic pt
                        JOIN student_profile sp ON sp.id=pt.profile_id JOIN users u ON u.id=sp.user_id
                        WHERE pt.topic_id=? AND u.role='student'
                          AND COALESCE((SELECT enabled FROM notification_preference np WHERE np.user_id=sp.user_id AND np.type=?), 1)=1""",
                     (topic_id, ntype)).fetchall()
    now = datetime.now().isoformat(timespec="seconds")
    d.executemany("INSERT INTO notification(user_id,type,material_id,quiz_id,message,created_at,is_read) VALUES(?,?,?,?,?,?,0)",
                  [(r[0], ntype, material_id, quiz_id, message, now) for r in rows])
    return len(rows)

@app.context_processor
def inject_unread():
    """Unread counter for the navigation bar (students only)."""
    if session.get("role") == "admin":   # US14/US16: work waiting for the admin (pending uploads + materials with open flags)
        try:
            return {"unread": 0, "admin_todo": q("""SELECT (SELECT COUNT(*) FROM material WHERE status='pending')
                + (SELECT COUNT(DISTINCT material_id) FROM material_flag WHERE status='open')""", one=True)[0]}
        except sqlite3.Error:
            return {"unread": 0, "admin_todo": 0}
    if session.get("role") != "student": return {"unread": 0}
    try:
        return {"unread": q("SELECT COUNT(*) FROM notification WHERE user_id=? AND is_read=0", (session["uid"],), one=True)[0]}
    except sqlite3.Error:
        return {"unread": 0}

# ---------- US3: Tag Learning Materials ----------
@app.route("/instructor", methods=["GET", "POST"])
@login_required("instructor")
def instructor():
    if request.method == "POST":
        f = request.form; file = request.files.get("file"); path = ""
        topic = q("SELECT * FROM topic WHERE id=?", (f.get("topic_id", ""),), one=True)
        if not f.get("title", "").strip() or not topic:
            flash(_("Укажите название и тему"))
        elif f.get("difficulty") not in LEVELS:
            flash(_("Выберите сложность материала"))
        else:
            if file and file.filename:
                path = stored_name(file.filename); os.makedirs(UPLOADS, exist_ok=True); file.save(os.path.join(UPLOADS, path))
            try:
                d = db()
                # US14: a new upload waits for the admin; students see it (and get the US9 notification) after approval
                d.execute("INSERT INTO material(title,file_path,topic_id,difficulty,uploaded_by,status) VALUES(?,?,?,?,?,'pending')",
                          (f["title"].strip(), path, topic["id"], f["difficulty"], session["uid"]))
                d.commit()
                flash(_("Материал размечен и отправлен на проверку администратору. Студенты увидят его после одобрения."))
            except sqlite3.Error:
                db().rollback(); flash(_(DB_ERROR))
                if path and os.path.exists(os.path.join(UPLOADS, path)): os.remove(os.path.join(UPLOADS, path))   # B13: no orphan file
        return redirect(url_for("instructor"))
    mats = q("""SELECT m.*, t.name topic, c.code, (SELECT ROUND(AVG(stars),1) FROM material_rating r WHERE r.material_id=m.id) avg_rating,
                (SELECT COUNT(*) FROM material_rating r WHERE r.material_id=m.id) n_ratings,
                (SELECT COUNT(*) FROM material_flag f WHERE f.material_id=m.id AND f.status='open') n_flags
                FROM material m JOIN topic t ON t.id=m.topic_id JOIN course c ON c.id=t.course_id ORDER BY c.code, t.name""")
    return render_template("instructor.html", mats=mats, levels=LEVELS, mat_status=MAT_STATUS,
                           topics=q("SELECT t.*, c.code FROM topic t JOIN course c ON c.id=t.course_id"))

def stored_name(filename):
    """US20 B1/B2: every upload gets a unique name on disk (two files called notes.pdf no longer overwrite each other)
    and keeps a readable, safe part of the original name; a name with only Cyrillic letters no longer crashes the upload."""
    base, ext = os.path.splitext(filename)
    safe = secure_filename(base)[:40] or "material"
    ext = secure_filename(ext.lstrip("."))[:10].lower()
    return f"{uuid.uuid4().hex[:8]}_{safe}" + (f".{ext}" if ext else "")

@app.route("/files/<name>")
@login_required()
def files(name):
    # US20 B5: students may download only files of APPROVED materials (pending / removed stay hidden, as on every other page)
    if session["role"] == "student" and not q("SELECT 1 FROM material WHERE file_path=? AND status='approved'", (name,), one=True):
        flash(_("Материал не найден или недоступен")); return redirect(url_for("recommendations"))
    return send_from_directory(UPLOADS, name)

# ---------- Course catalog: lesson text renderer ----------
def render_lesson(text):
    """Small, SAFE renderer for lesson texts: everything is HTML-escaped first, then only these marks become HTML:
    '## ' headings, '- ' bullets, '1. ' numbered items, ``` code blocks, `code`, **bold**, | tables |."""
    import re as _re
    from markupsafe import Markup, escape
    if not text: return Markup("")
    out, lines, i = [], text.replace("\r\n", "\n").split("\n"), 0
    inline = lambda t: _re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", _re.sub(r"`([^`]+)`", r"<code>\1</code>", str(escape(t))))
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            j = i + 1; code = []
            while j < len(lines) and not lines[j].startswith("```"): code.append(lines[j]); j += 1
            out.append(f"<pre><code>{escape(chr(10).join(code))}</code></pre>"); i = j + 1; continue
        if ln.startswith("## "): out.append(f"<h3>{inline(ln[3:])}</h3>")
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(set(c) <= set("-: ") for c in cells): rows.append(cells)
                i += 1
            head, body = rows[0], rows[1:]
            out.append("<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body) + "</table>"); continue
        elif ln.startswith("- ") or _re.match(r"\d+\. ", ln):
            tag = "ul" if ln.startswith("- ") else "ol"; items = []
            while i < len(lines) and (lines[i].startswith("- ") if tag == "ul" else _re.match(r"\d+\. ", lines[i])):
                items.append(inline(_re.sub(r"^(- |\d+\. )", "", lines[i]))); i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{x}</li>" for x in items) + f"</{tag}>"); continue
        elif ln.strip(): out.append(f"<p>{inline(ln)}</p>")
        i += 1
    return Markup("\n".join(out))
app.jinja_env.filters["lesson"] = render_lesson

def course_outline(cid, uid):
    """Topics of a course in order, each with its lessons (+ the student's status) and its quiz (+ last score)."""
    topics = q("SELECT * FROM topic WHERE course_id=? ORDER BY COALESCE(position, 99), id", (cid,))
    out = []
    for t in topics:
        lessons = q("""SELECT m.id, m.title, m.difficulty, m.minutes, COALESCE(mp.status,'not_started') progress FROM material m
                       LEFT JOIN material_progress mp ON mp.material_id=m.id AND mp.user_id=?
                       WHERE m.topic_id=? AND m.status='approved' ORDER BY CASE m.difficulty WHEN 'Beginner' THEN 0 WHEN 'Intermediate' THEN 1 ELSE 2 END, m.id""", (uid, t["id"]))
        quiz = q("""SELECT qz.id, qz.title, (SELECT COUNT(*) FROM quiz_question x WHERE x.quiz_id=qz.id) n,
                    (SELECT percent FROM quiz_result r WHERE r.quiz_id=qz.id AND r.user_id=? ORDER BY r.id DESC LIMIT 1) last
                    FROM quiz qz WHERE qz.topic_id=? ORDER BY qz.id LIMIT 1""", (uid, t["id"]), one=True)
        out.append({"id": t["id"], "name": t["name"], "lessons": lessons, "quiz": quiz})
    return out

def course_stats(outline):
    lessons = [l for t in outline for l in t["lessons"]]; quizzes = [t["quiz"] for t in outline if t["quiz"]]
    done = sum(1 for l in lessons if l["progress"] == "completed") + sum(1 for z in quizzes if z["last"] is not None)
    total = len(lessons) + len(quizzes)
    nxt = next(({"kind": "lesson", "id": l["id"], "title": l["title"]} for t in outline for l in t["lessons"] if l["progress"] != "completed"), None) \
        or next(({"kind": "quiz", "id": t["quiz"]["id"], "title": t["quiz"]["title"]} for t in outline if t["quiz"] and t["quiz"]["last"] is None), None)
    return {"lessons": len(lessons), "quizzes": len(quizzes), "done": done, "total": total,
            "pct": round(100 * done / total) if total else 0, "minutes": sum(l["minutes"] or 0 for l in lessons), "next": nxt}

def enrolled_ids(uid):
    p = get_profile(uid)
    return {r[0] for r in q("SELECT course_id FROM profile_course WHERE profile_id=?", (p["id"],))} if p else set()

@app.route("/courses")
@login_required("student")
def courses():
    uid = session["uid"]; mine = enrolled_ids(uid); cards = []
    for c in q("SELECT * FROM course ORDER BY code"):
        st = course_stats(course_outline(c["id"], uid))
        cards.append(dict({k: c[k] for k in c.keys()}, stats=st, enrolled=c["id"] in mine,
                          topics=[r[0] for r in q("SELECT name FROM topic WHERE course_id=? ORDER BY COALESCE(position,99), id", (c["id"],))]))
    cards.sort(key=lambda c: (not c["enrolled"], c["code"]))
    return render_template("courses.html", cards=cards)

@app.route("/course/<int:cid>")
@login_required("student")
def course_page(cid):
    uid = session["uid"]; c = q("SELECT * FROM course WHERE id=?", (cid,), one=True)
    if not c: flash(_("Курс не найден")); return redirect(url_for("courses"))
    outline = course_outline(cid, uid)
    return render_template("course.html", c=c, outline=outline, stats=course_stats(outline), enrolled=cid in enrolled_ids(uid))

@app.route("/course/<int:cid>/<action>", methods=["POST"])
@login_required("student")
def course_enroll(cid, action):
    uid = session["uid"]; p = get_profile(uid); c = q("SELECT * FROM course WHERE id=?", (cid,), one=True)
    if not c or action not in ("enroll", "leave"): flash(_("Курс не найден")); return redirect(url_for("courses"))
    if not p: flash(_("Сначала заполните профиль")); return redirect(url_for("profile"))
    try:
        d = db(); d.execute("DELETE FROM profile_course WHERE profile_id=? AND course_id=?", (p["id"], cid))
        if action == "enroll": d.execute("INSERT INTO profile_course VALUES(?,?)", (p["id"], cid))
        d.commit()
    except sqlite3.Error:
        db().rollback(); flash(_(DB_ERROR)); return redirect(url_for("course_page", cid=cid))
    flash(_("Вы записались на курс «{t}». Начните с первого урока!", t=c["title"]) if action == "enroll" else _("Вы покинули курс «{t}». Ваш прогресс сохранён.", t=c["title"]))
    return redirect(url_for("course_page", cid=cid))

def lesson_neighbours(m, uid):
    """Previous / next item of the same course (lessons and quizzes in syllabus order) for the lesson page."""
    cid = q("SELECT course_id FROM topic WHERE id=?", (m["topic_id"],), one=True)[0]
    seq = []
    for t in course_outline(cid, uid):
        seq += [("lesson", l["id"], l["title"]) for l in t["lessons"]]
        if t["quiz"]: seq.append(("quiz", t["quiz"]["id"], t["quiz"]["title"]))
    i = next((k for k, x in enumerate(seq) if x[0] == "lesson" and x[1] == m["id"]), None)
    course = q("SELECT * FROM course WHERE id=?", (cid,), one=True)
    if i is None: return course, None, None, None
    return course, (seq[i - 1] if i > 0 else None), (seq[i + 1] if i + 1 < len(seq) else None), (i + 1, len(seq))

# ---------- US4: Basic Recommendations ----------
def level_for(percent):
    """US7 rule set: quiz score (%) -> target difficulty of materials."""
    return LEVELS[0] if percent < LOW else LEVELS[1] if percent < HIGH else LEVELS[2]

def topic_levels(uid):
    """US7: {topic_id: {name, percent, target}} built from the student's latest quiz attempts per topic."""
    per = {}
    for r in q("""SELECT qr.topic_id, qr.percent, t.name FROM quiz_result qr JOIN topic t ON t.id=qr.topic_id
                  WHERE qr.user_id=? ORDER BY qr.id DESC""", (uid,)):
        d = per.setdefault(r["topic_id"], {"name": r["name"], "scores": []})
        if len(d["scores"]) < ADAPT_WINDOW: d["scores"].append(r["percent"])
    out = {}
    for tid, d in per.items():
        avg = round(sum(d["scores"]) / len(d["scores"]))
        out[tid] = {"name": d["name"], "percent": avg, "target": level_for(avg)}
    return out

def adaptive_summary(uid):
    """US7: one row per difficult topic of the student: last quiz percent and the level it leads to (None = no quiz yet)."""
    p = get_profile(uid)
    if not p: return []
    lv = topic_levels(uid)
    weak = q("SELECT t.id, t.name FROM topic t JOIN profile_topic pt ON pt.topic_id=t.id WHERE pt.profile_id=? ORDER BY t.name", (p["id"],))
    return [{"name": w["name"], "percent": lv[w["id"]]["percent"] if w["id"] in lv else None,
             "target": lv[w["id"]]["target"] if w["id"] in lv else None} for w in weak]

def rating_stats():
    """US13: {material_id: (average stars, number of ratings)} - read live, so a new rating changes the ranking at once."""
    return {r["material_id"]: (r["avg"], r["n"]) for r in
            q("SELECT material_id, AVG(stars) avg, COUNT(*) n FROM material_rating GROUP BY material_id")}

def recommend(uid, topic_id=None):
    """US4 + US7: materials on the student's difficult topics, not yet completed.
    Topics WITH quiz results are personalised and come first: closest to the target level first
    (the target comes from the quiz score of that topic only).
    Topics WITHOUT quiz results come after them with the Sprint 1 behaviour (easiest first)."""
    p = get_profile(uid)
    if not p: return []
    lv = topic_levels(uid); stats = rating_stats()
    if topic_id:   # US4: the student picked one topic on the Recommendations page -> materials of THAT topic only
        rows = q("""SELECT m.*, t.name topic FROM material m JOIN topic t ON t.id=m.topic_id
                    WHERE m.topic_id=? AND m.status='approved'
                      AND m.id NOT IN (SELECT material_id FROM material_progress WHERE user_id=? AND status='completed')""", (topic_id, uid))
    else:          # default: all difficult topics from the profile
        rows = q("""SELECT m.*, t.name topic FROM material m JOIN topic t ON t.id=m.topic_id
                    JOIN profile_topic pt ON pt.topic_id=t.id AND pt.profile_id=?
                    WHERE m.status='approved'   -- US14: only approved materials are recommended (read live, no cache)
                      AND m.id NOT IN (SELECT material_id FROM material_progress WHERE user_id=? AND status='completed')""", (p["id"], uid))
    out = []
    for m in rows:
        i, info = LEVELS.index(m["difficulty"]), lv.get(m["topic_id"])
        reason = _("You selected the topic {topic}", topic=m['topic']) if topic_id else _("You selected {topic} as a difficult topic", topic=m['topic'])
        if info:
            t = LEVELS.index(info["target"]); dist = abs(i - t)
            reason += ". " + _("Quiz result: {p}% → recommended level: {lvl}", p=info['percent'], lvl=info['target'])
        else:
            dist = i                      # no quiz data -> fallback to "easiest first"
        avg, n = stats.get(m["id"], (None, 0))
        if n: reason += ". " + _("Students rate it {avg}★ ({n})", avg=f"{avg:.1f}", n=n)
        out.append(dict(m, reason=reason, match=bool(info) and dist == 0, dist=dist, has_quiz=bool(info),
                        avg_rating=avg, n_ratings=n, rank_rating=avg if n else NEUTRAL_RATING))
    # US13: inside the same level distance, materials that students rated higher come first
    return sorted(out, key=lambda m: (not m["has_quiz"], m["dist"], -m["rank_rating"], LEVELS.index(m["difficulty"]), m["title"]))

@app.route("/recommendations")
@login_required("student")
def recommendations():
    if not get_profile(session["uid"]): return redirect(url_for("profile"))
    topics = q("SELECT t.id, t.name, c.code FROM topic t JOIN course c ON c.id=t.course_id ORDER BY c.code, t.name")
    sel = request.args.get("topic", type=int)
    chosen = next((t for t in topics if t["id"] == sel), None)
    return render_template("recs.html", recs=recommend(session["uid"], chosen["id"] if chosen else None),
                           summary=adaptive_summary(session["uid"]), topics=topics, chosen=chosen)

# ---------- US5: Instructor creates a topic quiz ----------
@app.route("/instructor/quiz", methods=["GET", "POST"])
@login_required("instructor")
def quiz_create():
    form = request.form if request.method == "POST" else {}
    if request.method == "POST":
        f = request.form; title = f.get("title", "").strip(); errors = []; questions = []
        if not title: errors.append(_("Укажите название квиза"))
        if not q("SELECT 1 FROM topic WHERE id=?", (f.get("topic_id", ""),), one=True):
            errors.append(_("Выберите тему квиза"))
        for i in range(1, MAX_Q + 1):
            text = f.get(f"q{i}_text", "").strip()
            opts = [f.get(f"q{i}_{k}", "").strip() for k in "abcd"]
            correct = f.get(f"q{i}_correct", "")
            if not text and not any(opts): continue                      # empty block is ignored
            if not text: errors.append(_("Вопрос {i}: введите текст вопроса", i=i))
            elif sum(1 for o in opts if o) < 2: errors.append(_("Вопрос {i}: нужно минимум 2 варианта ответа", i=i))
            elif correct not in tuple(LETTERS) or not opts[LETTERS.index(correct)]:   # tuple(): "" in "ABCD" would be True
                errors.append(_("Вопрос {i}: отметьте правильный ответ (он должен быть заполнен)", i=i))
            else: questions.append((text, *opts, correct))
        if not errors and len(questions) < MIN_Q: errors.append(_("Добавьте минимум {n} вопроса в квиз", n=MIN_Q))
        if not errors:
            try:
                d = db()
                qid = d.execute("INSERT INTO quiz(title,topic_id,created_by,created_at) VALUES(?,?,?,?)",
                                (title, f["topic_id"], session["uid"], datetime.now().isoformat(timespec="seconds"))).lastrowid
                d.executemany("INSERT INTO quiz_question(quiz_id,text,option_a,option_b,option_c,option_d,correct) VALUES(?,?,?,?,?,?,?)",
                              [(qid,) + x for x in questions])
                tname = d.execute("SELECT name FROM topic WHERE id=?", (f["topic_id"],)).fetchone()[0]
                notify(d, f["topic_id"], "new_quiz", None, qid, f"Новый квиз по теме «{tname}»: {title}")   # US9/US10
                d.commit()
                flash(_("Квиз «{title}» сохранён ({n} вопр.)", title=title, n=len(questions))); return redirect(url_for("quiz_create"))
            except sqlite3.Error:
                db().rollback(); errors.append(_(DB_ERROR))
        for e in errors: flash(e)
    quizzes = q("""SELECT qz.*, t.name topic, c.code, (SELECT COUNT(*) FROM quiz_question WHERE quiz_id=qz.id) n,
                   (SELECT COUNT(*) FROM quiz_result WHERE quiz_id=qz.id) attempts
                   FROM quiz qz JOIN topic t ON t.id=qz.topic_id JOIN course c ON c.id=t.course_id ORDER BY qz.id DESC""")
    return render_template("quiz_create.html", f=form, quizzes=quizzes, max_q=MAX_Q, min_q=MIN_Q,
                           topics=q("SELECT t.*, c.code FROM topic t JOIN course c ON c.id=t.course_id"))

# ---------- US6: Student takes a quiz and gets a score ----------
@app.route("/quizzes")
@login_required("student")
def quizzes():
    uid = session["uid"]; p = get_profile(uid)
    weak = {r[0] for r in q("SELECT topic_id FROM profile_topic WHERE profile_id=?", (p["id"],))} if p else set()
    rows = q("""SELECT qz.*, t.name topic, c.code, (SELECT COUNT(*) FROM quiz_question WHERE quiz_id=qz.id) n,
                (SELECT percent FROM quiz_result WHERE quiz_id=qz.id AND user_id=? ORDER BY id DESC LIMIT 1) last_percent
                FROM quiz qz JOIN topic t ON t.id=qz.topic_id JOIN course c ON c.id=t.course_id""", (uid,))
    rows = sorted([dict(r, weak=r["topic_id"] in weak) for r in rows], key=lambda r: (not r["weak"], r["code"], r["topic"]))
    return render_template("quizzes.html", quizzes=rows)

def last_result_id(uid, qid):
    r = q("SELECT id FROM quiz_result WHERE user_id=? AND quiz_id=? ORDER BY id DESC LIMIT 1", (uid, qid), one=True)
    return r["id"] if r else None

@app.route("/quiz/<int:qid>", methods=["GET", "POST"])
@login_required("student")
def quiz_take(qid):
    uid = session["uid"]; key = f"qt_{qid}"
    quiz = q("SELECT qz.*, t.name topic FROM quiz qz JOIN topic t ON t.id=qz.topic_id WHERE qz.id=?", (qid,), one=True)
    qs = q("SELECT * FROM quiz_question WHERE quiz_id=? ORDER BY id", (qid,)) if quiz else []
    if not quiz or not qs:
        flash(_("Квиз не найден или в нём пока нет вопросов")); return redirect(url_for("quizzes"))
    chosen = {}
    if request.method == "POST":
        f = request.form
        # one attempt = one token: a refresh / double click cannot record the same attempt twice
        if not f.get("token") or session.get(key) != f.get("token"):
            flash(_("Эта попытка уже отправлена. Чтобы пройти квиз снова, откройте его заново."))
            rid = last_result_id(uid, qid)
            return redirect(url_for("quiz_result", rid=rid) if rid else url_for("quizzes"))
        chosen = {x["id"]: f.get(f"ans_{x['id']}") for x in qs}
        if any(a not in tuple(LETTERS) for a in chosen.values()):
            flash(_("Ответьте на все вопросы, чтобы отправить квиз"))   # nothing is recorded
            return render_template("quiz_take.html", quiz=quiz, qs=qs, token=session[key], chosen=chosen, letters=LETTERS)
        score = sum(1 for x in qs if chosen[x["id"]] == x["correct"]); total = len(qs); percent = round(100 * score / total)
        try:
            d = db()
            rid = d.execute("INSERT INTO quiz_result(user_id,quiz_id,topic_id,score,total,percent,taken_at) VALUES(?,?,?,?,?,?,?)",
                            (uid, qid, quiz["topic_id"], score, total, percent, datetime.now().isoformat(timespec="seconds"))).lastrowid
            d.executemany("INSERT INTO quiz_answer VALUES(?,?,?,?)",
                          [(rid, x["id"], chosen[x["id"]], int(chosen[x["id"]] == x["correct"])) for x in qs])
            d.commit()
        except sqlite3.Error:
            db().rollback(); flash(_(DB_ERROR))
            return render_template("quiz_take.html", quiz=quiz, qs=qs, token=session[key], chosen=chosen, letters=LETTERS)
        session.pop(key, None)
        return redirect(url_for("quiz_result", rid=rid))
    session[key] = secrets.token_hex(8)
    return render_template("quiz_take.html", quiz=quiz, qs=qs, token=session[key], chosen=chosen, letters=LETTERS)

@app.route("/quiz/result/<int:rid>")
@login_required("student")
def quiz_result(rid):
    r = q("""SELECT qr.*, qz.title, t.name topic FROM quiz_result qr JOIN quiz qz ON qz.id=qr.quiz_id
             JOIN topic t ON t.id=qr.topic_id WHERE qr.id=? AND qr.user_id=?""", (rid, session["uid"]), one=True)
    if not r:
        flash(_("Результат не найден")); return redirect(url_for("quizzes"))
    review = []
    for a in q("SELECT qa.chosen, qa.is_correct, x.* FROM quiz_answer qa JOIN quiz_question x ON x.id=qa.question_id WHERE qa.result_id=? ORDER BY x.id", (rid,)):
        review.append({"text": a["text"], "ok": bool(a["is_correct"]),
                       "chosen": f"{a['chosen']}. {a['option_' + a['chosen'].lower()]}",
                       "correct": f"{a['correct']}. {a['option_' + a['correct'].lower()]}"})
    return render_template("quiz_result.html", r=r, review=review, target=level_for(r["percent"]))

# ---------- US8: Instructor Learning Analytics ----------
@app.route("/instructor/analytics")
@login_required("instructor")
def analytics():
    """Aggregated over ALL students: only counts and averages are shown, never a student's name or id."""
    topics = q("""SELECT t.name topic, c.code, COUNT(qr.id) attempts, COUNT(DISTINCT qr.user_id) students,
                  ROUND(AVG(qr.percent)) avg_percent,
                  (SELECT COUNT(*) FROM material m WHERE m.topic_id=t.id AND m.status='approved') materials
                  FROM quiz_result qr JOIN topic t ON t.id=qr.topic_id JOIN course c ON c.id=t.course_id
                  GROUP BY t.id ORDER BY AVG(qr.percent) ASC, COUNT(qr.id) DESC, t.name""")
    hard = q("""SELECT x.text, t.name topic, COUNT(*) answers, SUM(1 - a.is_correct) wrong,
                ROUND(100.0 * SUM(1 - a.is_correct) / COUNT(*)) wrong_pct
                FROM quiz_answer a JOIN quiz_question x ON x.id=a.question_id JOIN quiz qz ON qz.id=x.quiz_id
                JOIN topic t ON t.id=qz.topic_id GROUP BY x.id HAVING wrong > 0
                ORDER BY wrong_pct DESC, answers DESC LIMIT 5""")
    totals = q("SELECT COUNT(*) attempts, COUNT(DISTINCT user_id) students FROM quiz_result", one=True)
    return render_template("analytics.html", topics=topics, hard=hard, totals=totals, low=STRUGGLE_BELOW, high=HIGH)

# ---------- US9: Notifications ----------
@app.route("/notifications")
@login_required("student")
def notifications():
    uid = session["uid"]; items = []
    for n in q("""SELECT n.*, m.file_path, m.status mstatus, m.title mtitle, m.difficulty, qz.title qtitle, COALESCE(t1.name, t2.name) topic
                  FROM notification n LEFT JOIN material m ON m.id=n.material_id LEFT JOIN topic t1 ON t1.id=m.topic_id
                  LEFT JOIN quiz qz ON qz.id=n.quiz_id LEFT JOIN topic t2 ON t2.id=qz.topic_id
                  WHERE n.user_id=? ORDER BY n.id DESC""", (uid,)):
        if n["quiz_id"]: link, label = url_for("quiz_take", qid=n["quiz_id"]), _("Пройти квиз")
        elif n["file_path"] and n["mstatus"] == "approved": link, label = url_for("files", name=n["file_path"]), _("Открыть материал")
        else: link, label = url_for("recommendations"), _("Смотреть в рекомендациях")
        # the text is built again in the chosen language; the saved message is the fallback
        if n["type"] == "new_material" and n["mtitle"]:
            msg = _("Новый материал по теме «{topic}»: {title} ({level})", topic=n["topic"], title=n["mtitle"], level=n["difficulty"])
        elif n["type"] == "new_quiz" and n["qtitle"]:
            msg = _("Новый квиз по теме «{topic}»: {title}", topic=n["topic"], title=n["qtitle"])
        else: msg = n["message"]
        items.append(dict(n, link=link, label=label, message=msg))
    run("UPDATE notification SET is_read=1 WHERE user_id=? AND is_read=0", (uid,))   # opening the page marks them as read
    return render_template("notifications.html", items=items)

# ---------- US10: Notification Preferences ----------
@app.route("/notifications/settings", methods=["GET", "POST"])
@login_required("student")
def notification_settings():
    uid = session["uid"]
    prefs = {k: True for k in NOTIF_TYPES}                      # safe default: everything is ON
    for r in q("SELECT type, enabled FROM notification_preference WHERE user_id=?", (uid,)):
        if r["type"] in prefs: prefs[r["type"]] = bool(r["enabled"])
    if request.method == "POST":
        new = {k: bool(request.form.get(k)) for k in NOTIF_TYPES}
        try:
            d = db()
            d.executemany("INSERT OR REPLACE INTO notification_preference(user_id,type,enabled) VALUES(?,?,?)",
                          [(uid, k, int(v)) for k, v in new.items()])
            d.commit()
            flash(_("Настройки уведомлений сохранены")); return redirect(url_for("notification_settings"))
        except sqlite3.Error:
            db().rollback(); flash(_(DB_ERROR)); prefs = new       # keep what the student selected on screen
    return render_template("notification_settings.html", types=NOTIF_TYPES, prefs=prefs)

# ---------- US11: Personalized Weekly Study Plan ----------
def monday(d=None):
    d = d or date.today(); return d - timedelta(days=d.weekday())

def plan_topics(uid):
    """US11 prioritisation. Candidate topics = topics with a latest quiz score below HIGH (weak by data)
    + difficult topics from the profile that have no quiz yet. Topics with a latest score >= HIGH are mastered
    and never enter the plan. Score = weakness + goal relevance, highest first."""
    p = get_profile(uid); lv = topic_levels(uid)
    difficult = {r[0] for r in q("SELECT topic_id FROM profile_topic WHERE profile_id=?", (p["id"],))}
    active = {r[0] for r in q("SELECT course_id FROM profile_course WHERE profile_id=?", (p["id"],))}
    goals = (p["learning_goals"] or "").lower()
    out = []
    for t in q("SELECT t.id, t.name, t.course_id, c.code FROM topic t JOIN course c ON c.id=t.course_id"):
        info = lv.get(t["id"])
        if info and info["percent"] >= HIGH: continue                 # mastered -> not in the plan
        if not info and t["id"] not in difficult: continue
        weakness = 100 - info["percent"] if info else 50              # no quiz yet -> medium weakness
        why = [_("квиз {p}%", p=info['percent']) if info else _("квиза ещё не было")]
        score = weakness
        if t["id"] in difficult: score += 15; why.append(_("отмечена как сложная"))
        if t["course_id"] in active: score += 10; why.append(_("активный курс"))
        if t["name"].lower() in goals: score += 10; why.append(_("есть в целях"))
        out.append({"topic_id": t["id"], "name": t["name"], "code": t["code"], "percent": info["percent"] if info else None,
                    "score": score, "why": ", ".join(why)})
    return sorted(out, key=lambda x: (-x["score"], x["name"]))

def week_budget(uid):
    """US11 constraint: weekly workload depends on the number of active courses, clamped to a realistic range."""
    n = q("SELECT COUNT(*) FROM profile_course pc JOIN student_profile sp ON sp.id=pc.profile_id WHERE sp.user_id=?", (uid,), one=True)[0]
    return max(MIN_BUDGET, min(MAX_BUDGET, n * MIN_PER_COURSE)), n

def build_plan(uid):
    """Returns (topics, tasks, budget, dropped). Tasks of the weakest topic come first and are scheduled earliest in the week."""
    topics = plan_topics(uid); budget, _ = week_budget(uid); recs = recommend(uid)
    quiz_of = {}
    for z in q("SELECT id, title, topic_id FROM quiz ORDER BY id DESC"): quiz_of.setdefault(z["topic_id"], z)
    tasks = []
    for t in topics:
        own = []
        for m in [m for m in recs if m["topic_id"] == t["topic_id"]][:MATS_PER_TOPIC]:
            own.append({"kind": "material", "material_id": m["id"], "quiz_id": None, "minutes": TASK_MIN[m["difficulty"]],
                        "title": f"{m['title']} ({m['difficulty']})"})
        if not own:   # nothing left to read -> still give the student something to do for a weak topic
            own.append({"kind": "review", "material_id": None, "quiz_id": None, "minutes": TASK_MIN["review"],
                        "title": f"Повторить тему «{t['name']}»: конспект и задачи"})
        z = quiz_of.get(t["topic_id"])
        if z:
            own.append({"kind": "quiz", "material_id": None, "quiz_id": z["id"], "minutes": TASK_MIN["quiz"],
                        "title": f"{'Пройти снова' if t['percent'] is not None else 'Пройти'} квиз «{z['title']}»"})
        for x in own: x.update(topic_id=t["topic_id"], topic=t["name"], priority=t["score"])
        tasks.append(own)
    # schedule: earliest day with free capacity, a topic's quiz never before its materials
    cap = max(math.ceil(budget / STUDY_DAYS), max(TASK_MIN.values())); load = [0] * STUDY_DAYS; placed, dropped = [], 0
    for own in tasks:
        first = 0
        for x in own:
            day = next((d for d in range(first, STUDY_DAYS) if load[d] + x["minutes"] <= cap), None)
            if day is None or sum(load) + x["minutes"] > budget: dropped += 1; continue
            load[day] += x["minutes"]; first = day; placed.append(dict(x, day=day))
    return topics, placed, budget, dropped

def task_title(r, topic=None):
    """Plan task titles are saved in Russian; review / quiz titles are rebuilt in the chosen language."""
    title = r["title"]
    if r["kind"] == "review" and topic: return _("Повторить тему «{topic}»: конспект и задачи", topic=topic)
    if r["kind"] == "quiz" and "«" in title:
        name = title[title.index("«") + 1:title.rindex("»")]
        return _("Пройти снова квиз «{q}»", q=name) if title.startswith("Пройти снова") else _("Пройти квиз «{q}»", q=name)
    return title

def current_plan(uid):
    return q("SELECT * FROM study_plan WHERE user_id=? AND week_start=?", (uid, monday().isoformat()), one=True)

@app.route("/plan")
@login_required("student")
def study_plan():
    uid = session["uid"]
    if not get_profile(uid): return redirect(url_for("profile"))
    has_quiz = q("SELECT MAX(taken_at) last FROM quiz_result WHERE user_id=?", (uid,), one=True)["last"]
    plan = current_plan(uid); days = []; topics = []; skipped = []; stale = False; total = done_min = 0
    ws = monday()
    if plan:
        stale = bool(has_quiz and has_quiz > plan["created_at"])     # a newer quiz result -> plan should be refreshed
        rows = q("""SELECT pt.*, t.name topic, mp.status mstatus,
                    (SELECT COUNT(*) FROM quiz_result r WHERE r.user_id=? AND r.quiz_id=pt.quiz_id AND r.taken_at>=?) quiz_done
                    FROM study_plan_task pt JOIN topic t ON t.id=pt.topic_id
                    LEFT JOIN material_progress mp ON mp.material_id=pt.material_id AND mp.user_id=?
                    WHERE pt.plan_id=? ORDER BY pt.day, pt.position""", (uid, plan["created_at"], uid, plan["id"]))
        items = []; skipped = []
        for r in rows:
            done = (r["kind"] == "material" and r["mstatus"] == "completed") or (r["kind"] == "quiz" and r["quiz_done"] > 0)
            link = url_for("material_page", mid=r["material_id"]) if r["kind"] == "material" else \
                   url_for("quiz_take", qid=r["quiz_id"]) if r["kind"] == "quiz" else url_for("recommendations")
            r = dict(r, title=task_title(r, r["topic"]))
            if r["status"] == "skipped": skipped.append(dict(r, done=done, link=link)); continue   # US12: skipped -> out of the day list
            items.append(dict(r, done=done, link=link)); total += r["minutes"]; done_min += r["minutes"] if done else 0
        for d in range(7):
            days.append({"name": DAY_NAMES[d], "date": ws + timedelta(days=d), "tasks": [i for i in items if i["day"] == d]})
        topics = plan_topics(uid)
    return render_template("plan.html", plan=plan, days=days, topics=topics, has_quiz=has_quiz, stale=stale, n_tasks=sum(len(d["tasks"]) for d in days),
                           skipped=skipped, day_names=DAY_NAMES,
                           total=total, done_min=done_min, week=(ws, ws + timedelta(days=6)), today=date.today(),
                           budget=week_budget(uid))

@app.route("/plan/generate", methods=["POST"])
@login_required("student")
def plan_generate():
    uid = session["uid"]
    if not get_profile(uid): return redirect(url_for("profile"))
    if not q("SELECT 1 FROM quiz_result WHERE user_id=?", (uid,), one=True):
        flash(_("Не хватает данных о прогрессе: пройдите хотя бы один квиз, чтобы мы определили слабые темы."))
        return redirect(url_for("study_plan"))
    t0 = time.perf_counter()
    topics, tasks, budget, dropped = build_plan(uid)
    if not topics:
        flash(_("Слабых тем не найдено: по всем темам последний квиз ≥ 80%. Отметьте новые сложные темы в профиле или пройдите другие квизы."))
        return redirect(url_for("study_plan"))
    try:
        d = db(); ws = monday().isoformat(); now = datetime.now().isoformat(timespec="seconds")
        old = d.execute("SELECT id FROM study_plan WHERE user_id=? AND week_start=?", (uid, ws)).fetchone()
        if old:   # one plan per student per week: a new request replaces this week's plan
            d.execute("DELETE FROM study_plan_task WHERE plan_id=?", (old[0],)); d.execute("DELETE FROM study_plan WHERE id=?", (old[0],))
        ms = round(1000 * (time.perf_counter() - t0))
        pid = d.execute("INSERT INTO study_plan(user_id,week_start,created_at,budget_min,gen_ms) VALUES(?,?,?,?,?)",
                        (uid, ws, now, budget, ms)).lastrowid
        d.executemany("""INSERT INTO study_plan_task(plan_id,day,position,topic_id,kind,material_id,quiz_id,title,minutes,priority,status)
                         VALUES(?,?,?,?,?,?,?,?,?,?,'pending')""",
                      [(pid, x["day"], i, x["topic_id"], x["kind"], x["material_id"], x["quiz_id"], x["title"], x["minutes"], x["priority"])
                       for i, x in enumerate(tasks)])
        d.commit()
    except sqlite3.Error:
        db().rollback(); flash(_("План не создан.") + " " + _(DB_ERROR)); return redirect(url_for("study_plan"))
    msg = _("План на неделю составлен: {n} задач, {m} из {b} мин, слабая тема №1 — «{t}».", n=len(tasks), m=sum(x['minutes'] for x in tasks), b=budget, t=topics[0]['name'])
    if dropped: msg += " " + _("Ещё {d} задач не вошли в недельный лимит.", d=dropped)
    flash(msg); return redirect(url_for("study_plan"))

# ---------- US12: Adjust Study Plan Manually ----------
def own_task(uid, tid):
    """A task of the student's plan for the CURRENT week only (another student's task or an old week -> None)."""
    return q("""SELECT pt.* FROM study_plan_task pt JOIN study_plan p ON p.id=pt.plan_id
                WHERE pt.id=? AND p.user_id=? AND p.week_start=?""", (tid, uid, monday().isoformat()), one=True)

def change_task(tid, sql, args, ok_msg):
    """Saves one change at once; a database failure shows a warning and keeps the old plan."""
    try:
        d = db(); d.execute(sql, args); d.commit(); flash(ok_msg)
    except sqlite3.Error:
        db().rollback(); flash(_("Изменение не сохранено.") + " " + _(DB_ERROR))
    return redirect(url_for("study_plan"))

@app.route("/plan/task/<int:tid>/move", methods=["POST"])
@login_required("student")
def plan_task_move(tid):
    t = own_task(session["uid"], tid)
    if not t: flash(_("Задача не найдена в плане текущей недели")); return redirect(url_for("study_plan"))
    day = request.form.get("day", "")
    if not (day.lstrip("-").isdigit() and 0 <= int(day) < 7):           # constraint: never outside the current week
        flash(_("Нельзя перенести задачу за пределы текущей недели (Пн–Вс)")); return redirect(url_for("study_plan"))
    day = int(day)
    if day == t["day"]: return redirect(url_for("study_plan"))
    pos = q("SELECT COALESCE(MAX(position),0)+1 FROM study_plan_task WHERE plan_id=? AND day=?", (t["plan_id"], day), one=True)[0]
    return change_task(tid, "UPDATE study_plan_task SET day=?, position=?, status='pending' WHERE id=?", (day, pos, tid),
                       _("Задача «{t}» перенесена: {a} → {b}", t=task_title(t), a=_(DAY_NAMES[t['day']]), b=_(DAY_NAMES[day])))

@app.route("/plan/task/<int:tid>/skip", methods=["POST"])
@login_required("student")
def plan_task_skip(tid):
    t = own_task(session["uid"], tid)
    if not t: flash(_("Задача не найдена в плане текущей недели")); return redirect(url_for("study_plan"))
    return change_task(tid, "UPDATE study_plan_task SET status='skipped' WHERE id=?", (tid,), _("Задача «{t}» пропущена", t=task_title(t)))

@app.route("/plan/task/<int:tid>/restore", methods=["POST"])
@login_required("student")
def plan_task_restore(tid):
    t = own_task(session["uid"], tid)
    if not t: flash(_("Задача не найдена в плане текущей недели")); return redirect(url_for("study_plan"))
    return change_task(tid, "UPDATE study_plan_task SET status='pending' WHERE id=?", (tid,), _("Задача «{t}» возвращена в план", t=task_title(t)))

# ---------- US13: Rate and Give Feedback on Materials ----------
@app.route("/material/<int:mid>", methods=["GET", "POST"])
@login_required("student")
def material_page(mid):
    uid = session["uid"]
    m = q("SELECT m.*, t.name topic FROM material m JOIN topic t ON t.id=m.topic_id WHERE m.id=? AND m.status='approved'", (mid,), one=True)
    if not m:   # US14: pending / removed materials are not available to students
        flash(_("Материал не найден или недоступен")); return redirect(url_for("recommendations"))
    mine = q("SELECT * FROM material_rating WHERE user_id=? AND material_id=?", (uid, mid), one=True)
    form = {"stars": mine["stars"] if mine else 0, "comment": mine["comment"] if mine else ""}
    if request.method == "POST":
        stars = request.form.get("stars", ""); comment = request.form.get("comment", "").strip()
        form = {"stars": int(stars) if stars.isdigit() else 0, "comment": comment}
        if stars not in ("1", "2", "3", "4", "5"): flash(_("Выберите оценку от 1 до 5 звёзд"))
        elif len(comment) > COMMENT_MAX: flash(_("Комментарий слишком длинный (максимум {n} символов)", n=COMMENT_MAX))
        else:
            try:
                d = db(); now = datetime.now().isoformat(timespec="seconds")
                # one rating per (student, material): the primary key + UPSERT update the old row instead of adding a new one
                d.execute("""INSERT INTO material_rating(user_id,material_id,stars,comment,created_at,updated_at) VALUES(?,?,?,?,?,?)
                             ON CONFLICT(user_id,material_id) DO UPDATE SET stars=excluded.stars, comment=excluded.comment, updated_at=excluded.updated_at""",
                          (uid, mid, int(stars), comment, now, now))
                d.commit()
                flash(_("Оценка обновлена. Спасибо!") if mine else _("Спасибо! Оценка сохранена и уже учитывается в рекомендациях."))
                return redirect(url_for("material_page", mid=mid))
            except sqlite3.Error:
                db().rollback(); flash(_("Оценка не сохранена.") + " " + _(DB_ERROR))
    avg, n = rating_stats().get(mid, (None, 0))
    reviews = q("SELECT stars, comment, updated_at FROM material_rating WHERE material_id=? AND comment!='' ORDER BY updated_at DESC LIMIT 5", (mid,))
    status = q("SELECT status FROM material_progress WHERE user_id=? AND material_id=?", (uid, mid), one=True)
    my_flag = q("SELECT * FROM material_flag WHERE user_id=? AND material_id=? AND status='open'", (uid, mid), one=True)
    course, prev_item, next_item, pos = lesson_neighbours(m, uid)
    return render_template("material.html", m=m, mine=mine, form=form, avg=avg, n=n, reviews=reviews,
                           course=course, prev_item=prev_item, next_item=next_item, pos=pos,
                           status=status["status"] if status else "not_started", comment_max=COMMENT_MAX,
                           my_flag=my_flag, reasons=FLAG_REASONS, flag_max=FLAG_COMMENT_MAX)

# ---------- US16: Flag Low-Quality Material ----------
@app.route("/material/<int:mid>/flag", methods=["POST"])
@login_required("student")
def material_flag(mid):
    uid = session["uid"]
    m = q("SELECT id, title FROM material WHERE id=? AND status='approved'", (mid,), one=True)
    if not m:
        flash(_("Материал не найден или недоступен")); return redirect(url_for("recommendations"))
    reason = request.form.get("reason", ""); comment = request.form.get("comment", "").strip()
    already = _("Вы уже сообщили об этом материале — жалоба на рассмотрении у администратора.")
    if q("SELECT 1 FROM material_flag WHERE user_id=? AND material_id=? AND status='open'", (uid, mid), one=True):
        flash(already)
    elif reason not in FLAG_REASONS: flash(_("Выберите причину: устарел, содержит ошибки или другое"))
    elif reason == "other" and not comment: flash(_("Для причины «Другое» опишите проблему в комментарии"))
    elif len(comment) > FLAG_COMMENT_MAX: flash(_("Комментарий слишком длинный (максимум {n} символов)", n=FLAG_COMMENT_MAX))
    else:
        try:
            d = db()
            d.execute("INSERT INTO material_flag(user_id,material_id,reason,comment,status,created_at) VALUES(?,?,?,?,'open',?)",
                      (uid, mid, reason, comment, datetime.now().isoformat(timespec="seconds")))
            d.commit()
            flash(_("Спасибо! Жалоба отправлена администратору и уже в очереди на проверку."))
        except sqlite3.IntegrityError:          # two clicks at the same moment: the unique index keeps one open flag
            db().rollback(); flash(already)
        except sqlite3.Error:
            db().rollback(); flash(_("Жалоба не отправлена.") + " " + _(DB_ERROR))
    return redirect(url_for("material_page", mid=mid))

# ---------- US14: Admin Content Management Dashboard ----------
def flag_queue():
    """US16 -> US14: materials with OPEN flags, most flagged first, with every flag's reason and comment."""
    flags = q("""SELECT f.*, u.full_name student FROM material_flag f JOIN users u ON u.id=f.user_id
                 WHERE f.status='open' ORDER BY f.created_at DESC""")
    mats = q("""SELECT m.id, m.title, m.difficulty, m.status, t.name topic, c.code, COUNT(f.id) n, MAX(f.created_at) last
                FROM material_flag f JOIN material m ON m.id=f.material_id JOIN topic t ON t.id=m.topic_id JOIN course c ON c.id=t.course_id
                WHERE f.status='open' GROUP BY m.id ORDER BY n DESC, last DESC""")
    return [dict(m, flags=[dict(f, reason_label=FLAG_REASONS.get(f["reason"], f["reason"])) for f in flags if f["material_id"] == m["id"]])
            for m in mats]

@app.route("/admin/materials")
@login_required("admin")
def admin_materials():
    show = request.args.get("status", "all")
    if show not in MAT_STATUS: show = "all"
    rows = q("""SELECT m.*, t.name topic, c.code, u.full_name author, r.full_name reviewer,
                (SELECT COUNT(*) FROM material_flag f WHERE f.material_id=m.id AND f.status='open') n_flags,
                (SELECT ROUND(AVG(stars),1) FROM material_rating x WHERE x.material_id=m.id) avg_rating
                FROM material m JOIN topic t ON t.id=m.topic_id JOIN course c ON c.id=t.course_id
                LEFT JOIN users u ON u.id=m.uploaded_by LEFT JOIN users r ON r.id=m.reviewed_by
                ORDER BY CASE m.status WHEN 'pending' THEN 0 WHEN 'approved' THEN 1 ELSE 2 END, m.id DESC""")
    counts = {k: sum(1 for r in rows if r["status"] == k) for k in MAT_STATUS}
    mats = [r for r in rows if show == "all" or r["status"] == show]
    return render_template("admin_materials.html", mats=mats, counts=counts, total=len(rows), show=show,
                           status_names=MAT_STATUS, queue=flag_queue())

@app.route("/admin/materials/<int:mid>/<action>", methods=["POST"])
@login_required("admin")
def admin_material_action(mid, action):
    back = redirect(request.referrer or url_for("admin_materials"))
    m = q("SELECT m.*, t.name topic FROM material m JOIN topic t ON t.id=m.topic_id WHERE m.id=?", (mid,), one=True)
    if not m or action not in ("approve", "remove"):
        flash(_("Материал или действие не найдены")); return back
    new = "approved" if action == "approve" else "removed"
    if m["status"] == new:
        flash(_("Материал «{title}» уже имеет статус «{st}»", title=m['title'], st=_(MAT_STATUS[new]))); return back
    try:
        d = db(); now = datetime.now().isoformat(timespec="seconds"); n = 0
        d.execute("UPDATE material SET status=?, reviewed_by=?, reviewed_at=? WHERE id=?", (new, session["uid"], now, mid))
        if new == "removed":   # removing a material closes its open flags: the problem is solved
            d.execute("UPDATE material_flag SET status='resolved', resolved_at=?, resolved_by=? WHERE material_id=? AND status='open'",
                      (now, session["uid"], mid))
        elif not d.execute("SELECT 1 FROM notification WHERE material_id=?", (mid,)).fetchone():
            # US9: students are notified the first time a material becomes visible, in the same transaction
            n = notify(d, m["topic_id"], "new_material", mid, None,
                       f"Новый материал по теме «{m['topic']}»: {m['title']} ({m['difficulty']})")
        d.commit()
        flash(_("Материал «{title}» одобрен и уже доступен в рекомендациях. Уведомлений отправлено: {n}", title=m['title'], n=n) if new == "approved"
              else _("Материал «{title}» удалён: студенты больше не видят его в рекомендациях", title=m['title']))
    except sqlite3.Error:
        db().rollback(); flash(_("Статус не изменён.") + " " + _(DB_ERROR))
    return back

@app.route("/admin/flags/<int:mid>/dismiss", methods=["POST"])
@login_required("admin")
def admin_flags_dismiss(mid):
    """The admin checked the material and found it fine: open flags are closed, the material stays."""
    try:
        d = db(); now = datetime.now().isoformat(timespec="seconds")
        n = d.execute("UPDATE material_flag SET status='dismissed', resolved_at=?, resolved_by=? WHERE material_id=? AND status='open'",
                      (now, session["uid"], mid)).rowcount
        d.commit(); flash(_("Жалобы отклонены ({n}), материал остаётся в рекомендациях", n=n))
    except sqlite3.Error:
        db().rollback(); flash(_("Жалобы не обработаны.") + " " + _(DB_ERROR))
    return redirect(request.referrer or url_for("admin_materials"))

# ---------- US15: Admin User Account Management ----------
@app.route("/admin/users")
@login_required("admin")
def admin_users():
    search = request.args.get("q", "").strip(); role = request.args.get("role", "")
    sql = "SELECT * FROM users WHERE 1=1"; args = []
    if search: sql += " AND (full_name LIKE ? OR email LIKE ?)"; args += [f"%{search}%"] * 2
    if role in ROLES: sql += " AND role=?"; args.append(role)
    users = q(sql + " ORDER BY CASE role WHEN 'admin' THEN 0 WHEN 'instructor' THEN 1 ELSE 2 END, full_name", args)
    counts = q("""SELECT COUNT(*) total, SUM(is_active=0) inactive, SUM(role='student') students,
                  SUM(role='instructor') instructors, SUM(role='admin') admins FROM users""", one=True)
    return render_template("admin_users.html", users=users, roles=ROLES, counts=counts, search=search, role=role, me=session["uid"])

def change_user(uid_, field, value):
    """One account change with the US15 safety rules. Returns the message to show."""
    u = q("SELECT * FROM users WHERE id=?", (uid_,), one=True)
    if not u: return _("Пользователь не найден")
    if uid_ == session["uid"]:
        return _("Нельзя деактивировать собственный аккаунт") if field == "is_active" else _("Нельзя изменить собственную роль")
    losing_admin = u["role"] == "admin" and u["is_active"] and ((field == "role" and value != "admin") or (field == "is_active" and not value))
    if losing_admin and q("SELECT COUNT(*) FROM users WHERE role='admin' AND is_active=1", one=True)[0] <= 1:
        return _("Нельзя оставить платформу без активного администратора")
    try:
        d = db(); d.execute(f"UPDATE users SET {field}=? WHERE id=?", (value, uid_)); d.commit()
    except sqlite3.Error:
        db().rollback(); return _("Изменение не сохранено.") + " " + _(DB_ERROR)
    if field == "role": return _("Роль пользователя {name} изменена: {a} → {b}. Действует с его следующего действия.", name=u['full_name'], a=_(ROLES[u['role']]), b=_(ROLES[value]))
    return _("Аккаунт {name} активирован", name=u['full_name']) if value else _("Аккаунт {name} деактивирован: вход в систему заблокирован", name=u['full_name'])

@app.route("/admin/users/<int:uid_>/role", methods=["POST"])
@login_required("admin")
def admin_user_role(uid_):
    role = request.form.get("role", "")
    flash(change_user(uid_, "role", role) if role in ROLES else _("Выберите роль: Student, Instructor или Admin"))
    return redirect(request.referrer or url_for("admin_users"))

@app.route("/admin/users/<int:uid_>/password", methods=["POST"])
@login_required("admin")
def admin_user_password(uid_):
    """Forgot-password flow: the admin sets a random temporary password and tells it to the user."""
    u = q("SELECT * FROM users WHERE id=?", (uid_,), one=True)
    if not u: flash(_("Пользователь не найден")); return redirect(url_for("admin_users"))
    temp = secrets.token_urlsafe(6)
    try:
        d = db(); d.execute("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(temp), uid_)); d.commit()
        flash(_("Временный пароль для {name}: {pw} — передайте его пользователю, он сможет войти и продолжить работу.", name=u["full_name"], pw=temp))
    except sqlite3.Error:
        db().rollback(); flash(_("Изменение не сохранено.") + " " + _(DB_ERROR))
    return redirect(request.referrer or url_for("admin_users"))

@app.route("/admin/users/<int:uid_>/active", methods=["POST"])
@login_required("admin")
def admin_user_active(uid_):
    value = request.form.get("active", "")
    flash(change_user(uid_, "is_active", int(value)) if value in ("0", "1") else _("Неизвестное действие"))
    return redirect(request.referrer or url_for("admin_users"))

# ---------- Sprint 6: AI learning assistant (US17, US18, US19) ----------
CHAT_MAX = 500           # US17: max length of one question
CTX_ERROR = "Не удалось загрузить ваш профиль для ассистента (нет связи с базой данных). Попробуйте ещё раз."
AI_ERROR = "Ассистент сейчас не отвечает: нет связи с AI-сервисом. Ваш вопрос не потерян — отправьте его ещё раз."
SAVE_ERROR = "Разговор не сохранён: нет связи с базой данных. Попробуйте ещё раз."

def build_context(uid):
    """US18: everything the assistant knows about THIS student, built fresh from the database for every question,
    so a new quiz result or a profile change is used at once. Only the student's own rows are read."""
    u = q("SELECT full_name FROM users WHERE id=?", (uid,), one=True)
    p = get_profile(uid)
    others = q("SELECT full_name, email FROM users WHERE role='student' AND id<>?", (uid,))
    ctx = {"name": u["full_name"], "has_profile": bool(p), "goals": (p["learning_goals"] or "").strip() if p else "",
           "all_topics": [t["name"] for t in q("SELECT name FROM topic ORDER BY name")],
           "others": sorted({x for o in others for x in (o["full_name"].lower(), o["full_name"].split()[0].lower(), o["email"].lower())
                             if len(x) >= 4}),
           "courses": [], "topics": [], "weak": [], "recs": [], "quizzes": [], "plan": None,
           "progress": {"done": 0, "total": 0, "pct": 0}, "last_quiz": None,
           "built_at": datetime.now().isoformat(timespec="seconds")}
    if not p: return ctx
    lv = topic_levels(uid)
    difficult = {r[0] for r in q("SELECT topic_id FROM profile_topic WHERE profile_id=?", (p["id"],))}
    ctx["courses"] = [r["code"] for r in q("SELECT c.code FROM course c JOIN profile_course pc ON pc.course_id=c.id WHERE pc.profile_id=? ORDER BY c.code", (p["id"],))]
    enrolled = {r[0] for r in q("SELECT course_id FROM profile_course WHERE profile_id=?", (p["id"],))}
    ctx["topic_course"] = {r["name"]: f"{r['code']} {r['title']}" for r in q("SELECT t.name, c.code, c.title FROM topic t JOIN course c ON c.id=t.course_id")}
    for t in q("SELECT id, name, course_id FROM topic ORDER BY name"):
        info = lv.get(t["id"])
        # a topic the student works on: marked difficult, has a quiz result, or belongs to an enrolled course
        if not info and t["id"] not in difficult and t["course_id"] not in enrolled: continue
        ctx["topics"].append({"name": t["name"], "difficult": t["id"] in difficult, "percent": info["percent"] if info else None,
                              "target": info["target"] if info else None, "mastered": bool(info) and info["percent"] >= HIGH})
        # lessons of the topic the student has not completed yet (easiest first) - used when the topic has no recommendation
        ctx.setdefault("topic_lessons", {})[t["name"]] = [{"title": m["title"], "difficulty": m["difficulty"]} for m in q(
            """SELECT title, difficulty FROM material WHERE topic_id=? AND status='approved'
               AND id NOT IN (SELECT material_id FROM material_progress WHERE user_id=? AND status='completed')
               ORDER BY CASE difficulty WHEN 'Beginner' THEN 0 WHEN 'Intermediate' THEN 1 ELSE 2 END, id LIMIT 3""", (t["id"], uid))]
    ctx["weak"] = [{"name": t["name"], "percent": t["percent"]} for t in plan_topics(uid)]      # same priority as the study plan
    ctx["recs"] = [{"title": m["title"], "topic": m["topic"], "difficulty": m["difficulty"]} for m in recommend(uid)[:6]]
    weak_names = {t["name"] for t in ctx["weak"]}
    for z in q("""SELECT qz.id, qz.title, t.name topic FROM quiz qz JOIN topic t ON t.id=qz.topic_id ORDER BY qz.id DESC"""):
        if z["topic"] in weak_names and z["topic"] not in {x["topic"] for x in ctx["quizzes"]}:
            last = q("SELECT percent FROM quiz_result WHERE user_id=? AND quiz_id=? ORDER BY id DESC LIMIT 1", (uid, z["id"]), one=True)
            ctx["quizzes"].append({"title": z["title"], "topic": z["topic"], "percent": last["percent"] if last else None})
    ctx["quizzes"].sort(key=lambda z: [t["name"] for t in ctx["weak"]].index(z["topic"]))
    plan = current_plan(uid)
    if plan:
        tasks = []
        for r in q("""SELECT pt.*, tp.name topic, mp.status mstatus,
                      (SELECT COUNT(*) FROM quiz_result x WHERE x.user_id=? AND x.quiz_id=pt.quiz_id AND x.taken_at>=?) quiz_done
                      FROM study_plan_task pt JOIN topic tp ON tp.id=pt.topic_id
                      LEFT JOIN material_progress mp ON mp.material_id=pt.material_id AND mp.user_id=?
                      WHERE pt.plan_id=? AND pt.status<>'skipped' ORDER BY pt.day, pt.position""", (uid, plan["created_at"], uid, plan["id"])):
            done = (r["kind"] == "material" and r["mstatus"] == "completed") or (r["kind"] == "quiz" and r["quiz_done"] > 0)   # same rule as the plan page
            tasks.append({"title": task_title(r, r["topic"]), "topic": r["topic"], "day": r["day"], "minutes": r["minutes"], "done": done})
        today = date.today().weekday()
        ctx["plan"] = {"tasks": tasks, "today": today, "today_name": DAY_NAMES[today], "total": len(tasks), "done": sum(x["done"] for x in tasks)}
    total = q("SELECT COUNT(*) FROM material WHERE status='approved'", one=True)[0]
    done = q("SELECT COUNT(*) FROM material_progress mp JOIN material m ON m.id=mp.material_id WHERE mp.user_id=? AND mp.status='completed' AND m.status='approved'", (uid,), one=True)[0]
    ctx["progress"] = {"done": done, "total": total, "pct": round(100 * done / total) if total else 0}
    ctx["last_quiz"] = q("SELECT MAX(taken_at) FROM quiz_result WHERE user_id=?", (uid,), one=True)[0]
    ctx["built_at"] = datetime.now().isoformat(timespec="seconds")
    return ctx

def ai_mode():
    """'online' or 'offline' - chosen by the student on the Assistant page. Online needs a configured AI service;
    without one the assistant always works offline."""
    if not assistant.online_provider(): return "offline"
    return session.get("ai_mode", "online")

def ask_assistant(ctx, history, question):
    """US17: online language model (Groq) or the built-in offline assistant - same context, same limits.
    Questions about other students are refused locally, so they never reach the online service."""
    text = " " + question.lower().strip() + " "
    if ai_mode() == "offline" or assistant._mentions_other_student(text, ctx):
        return assistant.local_answer(ctx, question, _)
    return assistant.ask_online(ctx, history, question, session.get("lang", DEFAULT_LANG))

@app.route("/chat/mode", methods=["POST"])
@login_required("student")
def chat_mode():
    mode = request.form.get("mode", "")
    if mode == "online" and not assistant.online_provider():
        flash(_("Онлайн-режим сейчас недоступен. Используйте офлайн-ассистента."))
    elif mode in ("online", "offline"):
        session["ai_mode"] = mode
        flash(_("Онлайн-ассистент включён: ответы даёт AI на основе ваших данных.") if mode == "online" else _("Офлайн-ассистент включён: ответы строятся из ваших данных без интернета."))
    cid = request.form.get("conversation_id", type=int)
    return redirect(url_for("chat", c=cid) if cid else url_for("chat"))

def own_conversation(uid, cid):
    """US19: a student can only ever open their own conversations."""
    return q("SELECT * FROM chat_conversation WHERE id=? AND user_id=?", (cid, uid), one=True)

@app.route("/chat")
@login_required("student")
def chat():
    uid = session["uid"]
    convs = q("""SELECT c.*, (SELECT COUNT(*) FROM chat_message m WHERE m.conversation_id=c.id) n
                 FROM chat_conversation c WHERE c.user_id=?
                 ORDER BY c.updated_at DESC, (SELECT MAX(m.id) FROM chat_message m WHERE m.conversation_id=c.id) DESC""", (uid,))   # US19: most recent first
    cid = request.args.get("c", type=int); current = None
    if cid:
        current = own_conversation(uid, cid)
        if not current:
            flash(_("Чат не найден")); return redirect(url_for("chat"))
    elif convs and not request.args.get("new"):
        current = convs[0]                          # US19: reopening the assistant shows the last conversation
    messages = q("SELECT * FROM chat_message WHERE conversation_id=? ORDER BY id", (current["id"],)) if current else []
    try:
        ctx = build_context(uid)
    except sqlite3.Error:
        ctx = None; flash(_(CTX_ERROR))
    return render_template("chat.html", convs=convs, current=current, messages=messages, ctx=ctx, chat_max=CHAT_MAX,
                           engine=assistant.engine_name(), mode=ai_mode(), provider=assistant.provider_label(), draft=session.pop("chat_draft", ""), day_names=DAY_NAMES)

@app.route("/chat/send", methods=["POST"])
@login_required("student")
def chat_send():
    uid = session["uid"]; question = request.form.get("question", "").strip()
    cid = request.form.get("conversation_id", type=int)
    back = redirect(url_for("chat", c=cid) if cid else url_for("chat", new=1))
    conv = own_conversation(uid, cid) if cid else None
    if cid and not conv:
        flash(_("Чат не найден")); return redirect(url_for("chat"))
    if not question:
        flash(_("Введите вопрос")); return back
    if len(question) > CHAT_MAX:
        session["chat_draft"] = question[:CHAT_MAX]; flash(_("Вопрос слишком длинный (максимум {n} символов)", n=CHAT_MAX)); return back
    try:
        ctx = build_context(uid)                                         # US18: fresh context for every question
    except sqlite3.Error:
        session["chat_draft"] = question; flash(_(CTX_ERROR)); return back
    history = q("SELECT role, text FROM chat_message WHERE conversation_id=? ORDER BY id", (cid,)) if conv else []
    try:
        answer = ask_assistant(ctx, history, question)
    except assistant.AIServiceError:
        session["chat_draft"] = question; flash(_(AI_ERROR)); return back      # nothing is saved
    now = datetime.now().isoformat(timespec="seconds")
    try:                                                                 # US19: the turn is saved as one transaction
        d = db()
        if not conv:
            cid = d.execute("INSERT INTO chat_conversation(user_id,title,created_at,updated_at) VALUES(?,?,?,?)",
                            (uid, question[:60], now, now)).lastrowid
        else:
            d.execute("UPDATE chat_conversation SET updated_at=? WHERE id=?", (now, cid))
        d.executemany("INSERT INTO chat_message(conversation_id,user_id,role,text,created_at) VALUES(?,?,?,?,?)",
                      [(cid, uid, "user", question, now), (cid, uid, "assistant", answer, now)])
        d.commit()
    except sqlite3.Error:
        db().rollback(); session["chat_draft"] = question; flash(_(SAVE_ERROR)); return back
    return redirect(url_for("chat", c=cid) + "#last")

if __name__ == "__main__":
    # Local run: python app.py. On the server gunicorn imports `app` instead (see Procfile / render.yaml).
    try:
        prepare_storage()
    except (sqlite3.Error, OSError) as e:      # keep serving: /healthz says 503 and pages show the database warning
        log.error("Database is not available: %s", e)
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "5000")),
            debug=os.environ.get("FLASK_DEBUG", "1") == "1")
