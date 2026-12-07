@echo off
REM Mentora: first push to GitHub, one commit per stage of the project (in the order the project was developed).
REM Run this file inside the project folder AI_Learning_Support_Final after unpacking Mentora_repo_docs.zip into it.
REM Before running: create an EMPTY repository on github.com and put its address below.
set REPO=https://github.com/yerssbysm/mentora.git

git init
git branch -M main

REM ---------- .gitignore: secrets, virtual env, cache and user uploads stay out of git ----------
(
echo .venv/
echo __pycache__/
echo *.pyc
echo .env
echo uploads/*
echo !uploads/.keep
echo *.zip
) > .gitignore
git add docs/backlog
git commit -m "Product backlog: 22 user stories with estimations, sprints, owners and QA tests"
git add .gitignore README.md requirements.txt
git commit -m "Project setup: README, requirements, .gitignore"

REM ---------- Sprint 1: US1 profile, US2 dashboard, US3 material tagging, US4 recommendations ----------
git add app.py app.db static/style.css templates/base.html templates/login.html templates/register.html templates/profile_edit.html templates/dashboard.html templates/instructor.html templates/recs.html
git commit -m "Sprint 1: student profile, dashboard, material tagging, recommendations (US1-US4)"

REM ---------- Sprint 2: US5 quiz creation, US6 take quiz, US7 adaptive difficulty ----------
git add templates/quiz_create.html templates/quizzes.html templates/quiz_take.html templates/quiz_result.html
git commit -m "Sprint 2: topic quizzes, scoring and adaptive difficulty (US5-US7)"

REM ---------- Sprint 3: US8 analytics, US9 notifications, US10 notification settings ----------
git add templates/analytics.html templates/notifications.html templates/notification_settings.html
git commit -m "Sprint 3: instructor analytics, notifications and preferences (US8-US10)"

REM ---------- Sprint 4: US11 study plan, US12 adjust plan, US13 ratings ----------
git add templates/plan.html templates/material.html seed_sprint4_demo.py test_sprint4.py SPRINT4_NOTES.md
git commit -m "Sprint 4: weekly study plan, manual changes, ratings (US11-US13) + QA checks"

REM ---------- Sprint 5: US14 moderation, US15 user accounts, US16 flags ----------
git add templates/admin_materials.html templates/admin_users.html seed_sprint5_demo.py test_sprint5.py SPRINT5_NOTES.md
git commit -m "Sprint 5: admin content moderation, user accounts, flagging (US14-US16) + QA checks"

REM ---------- Sprint 6: US17-US19 AI assistant, languages ----------
git add assistant.py i18n.py templates/chat.html seed_sprint6_demo.py test_sprint6.py SPRINT6_NOTES.md
git commit -m "Sprint 6: AI learning assistant with personal context and chat history (US17-US19), RU/EN/KZ"

REM ---------- Sprint 7: US20 E2E tests + bug log, US21 deployment, US22 UI polish ----------
git add BUG_LOG.md test_sprint7.py check_mobile.py DEPLOY.md Procfile render.yaml Dockerfile .dockerignore pythonanywhere_wsgi.py verify_deploy.py .env.example uploads/.keep screenshots
git commit -m "Sprint 7: end-to-end tests, bug log, deployment files, responsive UI (US20-US22)"

REM ---------- After Sprint 7: design v2, Profile 2.0, course catalog ----------
git add templates/_brand.html templates/profile.html templates/courses.html templates/course.html templates/forgot.html static/favicon.svg static/login-bg.jpg course_catalog.py seed_courses.py seed_profile_demo.py cleanup_users.py SPRINT7_NOTES.md
git commit -m "Design v2 (Mentora brand), Profile 2.0, course catalog with 10 IT courses"

REM ---------- Documentation ----------
git add docs/architecture docs/data-model
git commit -m "Docs: system architecture diagram and E/R diagram"
git add docs/wireframes docs/screenshots
git commit -m "Docs: UI wireframes W1-W16 and screenshots of the implemented pages"
git add test_unit.py
git commit -m "Tests: unit tests for all 22 user stories"
git add docs/documentation
git commit -m "Docs: supplementary project documentation (PDF + DOCX)"

REM ---------- anything left (files changed in later commits) ----------
git add -A
git commit -m "Final state of the project"

git remote add origin %REPO%
git push -u origin main
echo Done. Open %REPO% in the browser.
pause
