"""Profile 2.0 demo data: fills "About me", study info and contacts of the demo student (no photo: upload one in the demo).
Usage:  python seed_profile_demo.py      (safe to run again)"""
import sqlite3
import app as webapp

DEMO = {"bio": "3rd-year Information Systems student. I like algorithms and backend development and I am preparing for the "
               "Data Structures final. Currently working on a Flask project with my team.",
        "faculty": "Engineering and Natural Sciences", "specialty": "Information Systems", "study_year": "3",
        "group_name": "IS-23-1", "telegram": "sdu_demo_student", "github": "sdu-demo-student", "linkedin": "", "student_id_no": "230103001"}


def main():
    webapp.init_db()                       # adds the Profile 2.0 columns to an older database
    con = sqlite3.connect(webapp.DB)
    con.execute(f"UPDATE student_profile SET {', '.join(k + '=?' for k in DEMO)} WHERE user_id=(SELECT id FROM users WHERE email='student.demo@sdu.edu.kz')",
                list(DEMO.values()))
    con.commit(); con.close()
    print("Demo student profile filled")


if __name__ == "__main__":
    main()
