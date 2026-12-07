# Deploying the system to a shared server (US21)

The app needs only Python 3.10+ and Flask. All data lives in **one folder** set by the `DATA_DIR` environment variable:
`DATA_DIR/app.db` (database) and `DATA_DIR/uploads/` (material files). Put `DATA_DIR` on a persistent disk and the data
survives restarts and new deployments. On the first start with an empty `DATA_DIR`, the demo database shipped with the
code is copied there and the tables are created automatically.

| Variable | Needed | Meaning |
|---|---|---|
| `SECRET_KEY` | yes | long random string; keeps users logged in across restarts |
| `DATA_DIR` | yes | folder on a persistent disk, e.g. `/var/data` |
| `SESSION_COOKIE_SECURE` | on HTTPS | `1` = session cookie only over HTTPS |
| `MAX_UPLOAD_MB` | no | upload limit, default 20 |
| `ANTHROPIC_API_KEY`, `CHAT_MODEL` | no | assistant answers through the Claude API instead of the built-in offline assistant |

## Option A — PythonAnywhere (free, recommended for the course)
The free plan gives a public address `https://<username>.pythonanywhere.com` and a disk that is kept between restarts.
1. Create a free account at pythonanywhere.com.
2. **Files** tab → upload `AI_Learning_Support_Final.zip` to `/home/<username>/`.
3. **Consoles** → Bash:
   ```
   unzip AI_Learning_Support_Final.zip
   mkdir -p ~/learning_data
   pip install --user -r AI_Learning_Support_Final/requirements.txt
   ```
4. **Web** tab → *Add a new web app* → *Manual configuration* → the newest Python 3 version.
5. In the same tab open the *WSGI configuration file*, replace its content with `pythonanywhere_wsgi.py`
   from the project, change `USER` and `SECRET_KEY`, save.
6. *Static files*: URL `/static/` → directory `/home/<username>/AI_Learning_Support_Final/static`.
7. Turn on *Force HTTPS*, press **Reload**. Open the address from your phone on mobile data to check outside access.

Free web apps must be extended once every 3 months (button in the Web tab).

## Option B — Render (Blueprint) or any Docker host
- **Render:** push the folder to GitHub → Render → *New* → *Blueprint* → choose the repository. `render.yaml` creates the web
  service, a 1 GB disk at `/var/data`, a random `SECRET_KEY` and the health check `/healthz`. A persistent disk needs the
  paid *Starter* instance. On a free instance the disk is wiped on every restart, which fails the US21 persistence rule.
- **Docker** (Railway, Fly.io, a university VM): `docker build -t learning-support .` then
  `docker run -p 8000:8000 -v learning_data:/data -e SECRET_KEY=... learning-support`. The volume `/data` keeps the data.
- **Procfile** platforms: `gunicorn app:app` is already set; add a volume and point `DATA_DIR` to it.

## After every deployment
```
python verify_deploy.py https://<your-address>
```
The script checks that `/healthz` answers (app started, database reachable), that the server runs **exactly** the code of
this tested folder (code fingerprint), that the login page opens from your network and that the demo student can sign in.
`4 of 4 deployment checks pass` = deployed version is in sync with the tested codebase.

**Monitoring:** `/healthz` returns `503` when the database is lost; the platform's health check (Render, Docker
`HEALTHCHECK`) marks the service unhealthy and the error is written to the server log (`Database is not available ...`).
On PythonAnywhere, the error log is in the Web tab.

**Before the presentation:** change the admin password (`admin@sdu.edu.kz / admin123`) and share only the student and
instructor demo accounts with evaluators.
