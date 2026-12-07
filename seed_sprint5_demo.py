"""Sprint 5 demo data (US14, US15, US16). Safe to run many times: it only ADDS what is missing.
Run:  python seed_sprint5_demo.py      (also runs the Sprint 4 seed first)
Admin for the live demo:  admin@sdu.edu.kz / admin123
"""
import sqlite3
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
import app as webapp
import seed_sprint4_demo as seed4

PENDING = [  # US14: uploads waiting for the admin (title, topic, level)
    ("Quick Sort Step by Step", "Sorting", "Intermediate"),
    ("Loops Cheat Sheet (2012 scan)", "Loops", "Beginner"),
]
FLAGS = [    # US16: open flags from students (student email, material title, reason, comment)
    ("aruzhan.demo@sdu.edu.kz", "Binary Trees Intro", "outdated", "Pictures and code are from a very old Java version"),
    ("dias.demo@sdu.edu.kz", "Binary Trees Intro", "incorrect", "The inorder example prints the nodes in the wrong order"),
]
INACTIVE = ("timur.demo@sdu.edu.kz", "Timur Demo")   # US15: an account that was already deactivated

def main():
    seed4.webapp.DB = webapp.DB; seed4.main()          # users, quizzes, ratings from Sprint 4
    con = sqlite3.connect(webapp.DB); t = datetime.now() - timedelta(hours=2); added = 0
    teacher = con.execute("SELECT id FROM users WHERE role='instructor' ORDER BY id").fetchone()[0]
    for title, topic, level in PENDING:
        if con.execute("SELECT 1 FROM material WHERE title=?", (title,)).fetchone(): continue
        con.execute("INSERT INTO material(title,file_path,topic_id,difficulty,uploaded_by,status) SELECT ?, '', id, ?, ?, 'pending' FROM topic WHERE name=?",
                    (title, level, teacher, topic)); added += 1
    for email, title, reason, comment in FLAGS:
        u = con.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone(); m = con.execute("SELECT id FROM material WHERE title=?", (title,)).fetchone()
        if not u or not m or con.execute("SELECT 1 FROM material_flag WHERE user_id=? AND material_id=?", (u[0], m[0])).fetchone(): continue
        t += timedelta(minutes=7)
        con.execute("INSERT INTO material_flag(user_id,material_id,reason,comment,status,created_at) VALUES(?,?,?,?,'open',?)",
                    (u[0], m[0], reason, comment, t.isoformat(timespec="seconds"))); added += 1
    if not con.execute("SELECT 1 FROM users WHERE email=?", (INACTIVE[0],)).fetchone():
        con.execute("INSERT INTO users(full_name,email,password_hash,role,is_active) VALUES(?,?,?,'student',0)",
                    (INACTIVE[1], INACTIVE[0], generate_password_hash("student123"))); added += 1
    con.commit(); con.close()
    print(f"Sprint 5 demo rows added: {added}. Admin: admin@sdu.edu.kz / admin123")

if __name__ == "__main__":
    main()
