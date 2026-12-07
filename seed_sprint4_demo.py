"""Sprint 4 demo data (US11, US13). Safe to run many times: it only ADDS demo users that do not exist yet.
Run once after the first start of app.py:   python seed_sprint4_demo.py
Demo student for the live demo:  student.demo@sdu.edu.kz / student123
"""
import sqlite3, os
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
import app as webapp

DEMO = [  # email, name, active course ids, difficult topic names, goals, {topic: correct answers}, {material title: (stars, comment)}
    ("student.demo@sdu.edu.kz", "Demo Student", [1, 2], ["Recursion", "Trees", "Sorting"],
     "Pass the Data Structures final with an A: understand recursion and trees",
     {"SQL Joins": 3, "Trees": 2, "Recursion": 1}, {}),
    ("aruzhan.demo@sdu.edu.kz", "Aruzhan Demo", [1, 2], ["Recursion", "Trees"], "Get ready for midterm",
     {"Recursion": 2}, {"Recursion Basics": (5, "Clear examples, the stack drawing helped a lot"),
                        "Tree Traversal": (4, "Good, but needs more practice tasks"),
                        "Binary Trees Intro": (2, "Too short, outdated pictures")}),
    ("dias.demo@sdu.edu.kz", "Dias Demo", [2, 3], ["Trees", "SQL Joins"], "Improve my GPA",
     {"Trees": 1}, {"Recursion Basics": (4, ""), "Tree Traversal": (5, "Best explanation of inorder"),
                    "Binary Trees Intro": (2, "")}),
]

def main():
    webapp.init_db()
    con = sqlite3.connect(webapp.DB); added = 0
    t = datetime.now() - timedelta(hours=3)
    for email, name, courses, topics, goals, quiz_correct, ratings in DEMO:
        if con.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone(): continue
        uid = con.execute("INSERT INTO users(full_name,email,password_hash,role) VALUES(?,?,?,'student')",
                          (name, email, generate_password_hash("student123"))).lastrowid
        pid = con.execute("INSERT INTO student_profile(user_id,learning_goals,created_at) VALUES(?,?,?)",
                          (uid, goals, t.isoformat(timespec="seconds"))).lastrowid
        con.executemany("INSERT INTO profile_course VALUES(?,?)", [(pid, c) for c in courses])
        for tn in topics:
            con.execute("INSERT INTO profile_topic SELECT ?, id FROM topic WHERE name=?", (pid, tn))
        for tn, k in quiz_correct.items():
            qz = con.execute("SELECT qz.id, qz.topic_id FROM quiz qz JOIN topic t ON t.id=qz.topic_id WHERE t.name=? ORDER BY qz.id LIMIT 1", (tn,)).fetchone()
            if not qz: continue
            qs = con.execute("SELECT id, correct FROM quiz_question WHERE quiz_id=? ORDER BY id", (qz[0],)).fetchall()
            k = min(k, len(qs)); t += timedelta(minutes=5)
            rid = con.execute("INSERT INTO quiz_result(user_id,quiz_id,topic_id,score,total,percent,taken_at) VALUES(?,?,?,?,?,?,?)",
                              (uid, qz[0], qz[1], k, len(qs), round(100 * k / len(qs)), t.isoformat(timespec="seconds"))).lastrowid
            for i, (qid, correct) in enumerate(qs):
                wrong = next(L for L in "ABCD" if L != correct)
                con.execute("INSERT INTO quiz_answer VALUES(?,?,?,?)", (rid, qid, correct if i < k else wrong, int(i < k)))
        for title, (stars, comment) in ratings.items():
            m = con.execute("SELECT id FROM material WHERE title=?", (title,)).fetchone()
            if m:
                con.execute("INSERT OR IGNORE INTO material_rating VALUES(?,?,?,?,?,?)",
                            (uid, m[0], stars, comment, t.isoformat(timespec="seconds"), t.isoformat(timespec="seconds")))
        added += 1
    con.commit(); con.close()
    print(f"Demo students added: {added}. Log in as student.demo@sdu.edu.kz / student123")

if __name__ == "__main__":
    main()
