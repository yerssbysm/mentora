"""Removes every account except the three demo accounts, together with all of their data
(profile, quiz results, progress, plans, ratings, flags, notifications, chats).
Usage:  python cleanup_users.py"""
import sqlite3
import app as webapp

KEEP = ("student.demo@sdu.edu.kz", "teacher@sdu.edu.kz", "admin@sdu.edu.kz")


def main():
    webapp.init_db()
    con = sqlite3.connect(webapp.DB)
    gone = [r[0] for r in con.execute(f"SELECT id FROM users WHERE lower(email) NOT IN ({','.join('?' * len(KEEP))})", KEEP)]
    if not gone: print("Nothing to remove"); return
    ids = ",".join(map(str, gone))
    teacher = con.execute("SELECT id FROM users WHERE email='teacher@sdu.edu.kz'").fetchone()[0]
    con.executescript(f"""
        DELETE FROM quiz_answer WHERE result_id IN (SELECT id FROM quiz_result WHERE user_id IN ({ids}));
        DELETE FROM quiz_result WHERE user_id IN ({ids});
        DELETE FROM study_plan_task WHERE plan_id IN (SELECT id FROM study_plan WHERE user_id IN ({ids}));
        DELETE FROM study_plan WHERE user_id IN ({ids});
        DELETE FROM chat_message WHERE conversation_id IN (SELECT id FROM chat_conversation WHERE user_id IN ({ids}));
        DELETE FROM chat_conversation WHERE user_id IN ({ids});
        DELETE FROM profile_course WHERE profile_id IN (SELECT id FROM student_profile WHERE user_id IN ({ids}));
        DELETE FROM profile_topic WHERE profile_id IN (SELECT id FROM student_profile WHERE user_id IN ({ids}));
        DELETE FROM student_profile WHERE user_id IN ({ids});
        DELETE FROM material_progress WHERE user_id IN ({ids});
        DELETE FROM material_rating WHERE user_id IN ({ids});
        DELETE FROM material_flag WHERE user_id IN ({ids});
        DELETE FROM notification WHERE user_id IN ({ids});
        DELETE FROM notification_preference WHERE user_id IN ({ids});
        UPDATE material SET uploaded_by={teacher} WHERE uploaded_by IN ({ids});
        UPDATE quiz SET created_by={teacher} WHERE created_by IN ({ids});
        UPDATE material SET reviewed_by=NULL WHERE reviewed_by IN ({ids});
        UPDATE material_flag SET resolved_by=NULL WHERE resolved_by IN ({ids});
        DELETE FROM users WHERE id IN ({ids});
    """)
    con.commit(); con.execute("VACUUM"); con.close()
    print(f"Removed {len(gone)} accounts. Left: {', '.join(KEEP)}")


if __name__ == "__main__":
    main()
