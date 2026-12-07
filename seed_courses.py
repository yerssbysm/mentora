"""Loads the 10-course catalog (course_catalog.py) into the database. Safe to run many times:
existing courses / topics / lessons / quizzes are updated or skipped, nothing is duplicated.
Usage:  python seed_courses.py"""
import sqlite3
from datetime import datetime
import app as webapp
from course_catalog import COURSES


def main():
    webapp.init_db()
    con = sqlite3.connect(webapp.DB)
    teacher = con.execute("SELECT id FROM users WHERE role='instructor' ORDER BY id").fetchone()[0]
    now = datetime.now().isoformat(timespec="seconds")
    n = {"courses": 0, "topics": 0, "lessons": 0, "quizzes": 0}
    for c in COURSES:
        row = con.execute("SELECT id FROM course WHERE code=?", (c["code"],)).fetchone()
        vals = (c["title"], c["description"], c["level"], c["provider"][0], c["provider"][1])
        if row:
            cid = row[0]; con.execute("UPDATE course SET title=?, description=?, level=?, provider=?, provider_url=? WHERE id=?", vals + (cid,))
        else:
            cid = con.execute("INSERT INTO course(title,description,level,provider,provider_url,code) VALUES(?,?,?,?,?,?)", vals + (c["code"],)).lastrowid
            n["courses"] += 1
        for pos, t in enumerate(c["topics"], 1):
            trow = con.execute("SELECT id FROM topic WHERE course_id=? AND name=?", (cid, t["name"])).fetchone()
            if trow: tid = trow[0]
            else:
                tid = con.execute("INSERT INTO topic(course_id,name) VALUES(?,?)", (cid, t["name"])).lastrowid; n["topics"] += 1
            con.execute("UPDATE topic SET position=? WHERE id=?", (pos, tid))
            for title, (content, (src, url), minutes) in t.get("existing", {}).items():      # lessons that existed since Sprint 1
                con.execute("UPDATE material SET content=?, source=?, url=?, minutes=? WHERE topic_id=? AND title=?",
                            (content, src, url, minutes, tid, title))
            for title, level, content, (src, url), minutes in t.get("materials", []):
                if not con.execute("SELECT 1 FROM material WHERE topic_id=? AND title=?", (tid, title)).fetchone():
                    con.execute("""INSERT INTO material(title,file_path,topic_id,difficulty,uploaded_by,status,reviewed_by,reviewed_at)
                                   VALUES(?,'',?,?,?,'approved',NULL,?)""", (title, tid, level, teacher, now)); n["lessons"] += 1
                con.execute("UPDATE material SET content=?, source=?, url=?, minutes=?, difficulty=? WHERE topic_id=? AND title=?",
                            (content, src, url, minutes, level, tid, title))
            if t.get("quiz"):
                qtitle = f"{t['name']} quiz"
                if not con.execute("SELECT 1 FROM quiz WHERE topic_id=? AND title=?", (tid, qtitle)).fetchone():
                    qid = con.execute("INSERT INTO quiz(title,topic_id,created_by,created_at) VALUES(?,?,?,?)", (qtitle, tid, teacher, now)).lastrowid
                    con.executemany("INSERT INTO quiz_question(quiz_id,text,option_a,option_b,option_c,option_d,correct) VALUES(?,?,?,?,?,?,?)",
                                    [(qid,) + x for x in t["quiz"]]); n["quizzes"] += 1
    con.commit()
    total = {k: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for k, t in (("courses", "course"), ("topics", "topic"), ("lessons", "material"), ("quizzes", "quiz"))}
    con.close()
    print(f"Added: {n}. In the database now: {total}")


if __name__ == "__main__":
    main()
