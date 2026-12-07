"""Sprint 6 demo data (US17-US19). Safe to run many times: it only ADDS what is missing.
Run:  python seed_sprint6_demo.py      (also runs the Sprint 4 and Sprint 5 seeds first)
Adds two saved assistant conversations for the demo student, so the history list is not empty.
The answers are produced by the real built-in assistant from the student's own data.
"""
import sqlite3
from datetime import datetime, timedelta
import app as webapp
import seed_sprint5_demo as seed5

STUDENT = "student.demo@sdu.edu.kz"
CONVERSATIONS = [   # (days ago, questions in that conversation)
    (3, ["Что почитать по Trees?", "Какой квиз пройти?"]),
    (1, ["На чём мне сосредоточиться?"]),
]

def main():
    seed5.webapp.DB = webapp.DB; seed5.main()
    webapp.init_db()                                   # creates the Sprint 6 tables if they are missing
    con = sqlite3.connect(webapp.DB); added = 0
    uid = con.execute("SELECT id FROM users WHERE email=?", (STUDENT,)).fetchone()[0]
    with webapp.app.test_request_context():
        ctx = webapp.build_context(uid)
        for days, questions in CONVERSATIONS:
            if con.execute("SELECT 1 FROM chat_conversation WHERE user_id=? AND title=?", (uid, questions[0])).fetchone(): continue
            t = (datetime.now() - timedelta(days=days)).replace(microsecond=0)
            cid = con.execute("INSERT INTO chat_conversation(user_id,title,created_at,updated_at) VALUES(?,?,?,?)",
                              (uid, questions[0], t.isoformat(), t.isoformat())).lastrowid
            for qn in questions:
                ans = webapp.assistant.local_answer(ctx, qn, webapp._)
                con.executemany("INSERT INTO chat_message(conversation_id,user_id,role,text,created_at) VALUES(?,?,?,?,?)",
                                [(cid, uid, "user", qn, t.isoformat()), (cid, uid, "assistant", ans, t.isoformat())])
                t += timedelta(minutes=2)
            con.execute("UPDATE chat_conversation SET updated_at=? WHERE id=?", (t.isoformat(), cid)); added += 1
    con.commit(); con.close()
    print(f"Sprint 6 demo conversations added: {added}")

if __name__ == "__main__":
    main()
