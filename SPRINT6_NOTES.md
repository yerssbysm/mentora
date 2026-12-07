# Sprint 6 (US17, US18, US19) — done

Run: `python app.py` → http://127.0.0.1:5000 → log in as `student.demo@sdu.edu.kz / student123` → **Assistant** in the menu.
Checks: `python test_sprint6.py` (23 checks from the QA sheets, runs on a copy of app.db). Sprint 5 (26) and Sprint 4 (28) checks still pass.
Demo data on a fresh DB: `python seed_sprint6_demo.py` (runs the Sprint 4 and 5 seeds too, adds two saved conversations).

## How the assistant answers
- **Default: built-in assistant, works offline.** `assistant.py → local_answer()` recognises the question (plan, weak topics,
  a topic name, materials, quizzes, progress, goals; Russian, English and Kazakh words) and builds the answer ONLY from the
  student's own context. No internet or API key is needed for the demo.
- **Optional: Claude API.** If the environment variable `ANTHROPIC_API_KEY` is set (optional `CHAT_MODEL`), the same context
  is sent to the Claude API with a system prompt that limits answers to the student's own data (`assistant.ask_claude()`).
  The page shows which mode is on. Windows: `set ANTHROPIC_API_KEY=...` before `python app.py`.

## US17 – AI chatbot for learning support questions (`/chat`)
- Student only (`login_required("student")`); instructor, admin and guests are redirected.
- Answers about the study plan (today's tasks, next tasks, tasks left from earlier days), weak topics, a named topic,
  materials, quizzes, progress and goals. Suggested questions are one click.
- Questions about other students (their names, emails or "other students") are refused; unrelated questions get a
  "I only answer questions about your courses..." reply. Other users' names are used only to detect such questions and
  are never sent to the AI service.
- Question required, max 500 characters. AI service failure (no connection / timeout) → warning, question kept in the
  box, nothing saved.

## US18 – Chatbot uses the student's weak topics as context
- `build_context(uid)` collects goals, courses, topics with latest quiz %, weak topics in the same priority order as the
  study plan, top recommendations, quizzes for weak topics, this week's plan and progress.
- It is rebuilt from the database **before every answer**, so a new quiz result or a profile change is used at once
  (the "refresh trigger" from the backlog = no cache at all). The side panel "What the assistant knows about you" shows it.
- Only the student's own rows are read. Context loading failure → warning, no invented answer.

## US19 – Save chat history to profile
- New tables `chat_conversation` (user_id, title, created_at, updated_at) and `chat_message` (conversation_id, user_id,
  role, text, created_at). Each turn (question + answer) is saved in ONE transaction.
- Reopening the assistant shows the last conversation; the history list is most recent first; "New chat" starts a new one.
- A student can open and write only into their own conversations (checked on the server for `/chat?c=` and `/chat/send`).
- Save failure → warning, nothing half-saved.

## Demo script (≈3 min)
1. Student → Study Plan → build the plan (if not built). 2. Assistant: history already has 2 conversations.
3. "What should I focus on?" → Recursion 25% without telling it. 4. "What's on my plan today?" → real tasks.
5. "What are Aruzhan's weak topics?" → refused. 6. Take the Recursion quiz with all answers right → ask again → Recursion is mastered.
7. Switch EN / KZ → the assistant answers in that language. 8. Log out and in → the conversations are still there.
