"""US22 check: opens every main page on a laptop (1280 px), a phone (390 px) and a very small phone (320 px)
and checks that nothing is wider than the screen (no overlapping or cut-off content). Saves a screenshot of each view.
Usage:  python check_mobile.py [screenshots folder]        (needs: pip install playwright && playwright install chromium)
Runs the app on a COPY of app.db, so the demo data is not changed. Exit code 0 = every view fits."""
import sys, os, shutil, subprocess, tempfile, time, json, urllib.request
from playwright.sync_api import sync_playwright

proj = os.path.dirname(os.path.abspath(__file__))
out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(proj, "screenshots"))
port = sys.argv[2] if len(sys.argv) > 2 else "5055"
os.makedirs(out, exist_ok=True)
tmp = tempfile.mkdtemp()
shutil.copy(os.path.join(proj, "app.db"), os.path.join(tmp, "app.db"))
env = dict(os.environ, DATA_DIR=tmp, PORT=port, FLASK_DEBUG="0")
code = ("import sys,os; sys.path.insert(0, r'%s'); os.chdir(r'%s'); import app as A; "
        "A.DB=os.path.join(r'%s','app.db'); A.init_db() if hasattr(A,'init_db') else None; "
        "A.app.run(port=%s, debug=False)") % (proj, proj, tmp, port)
srv = subprocess.Popen([sys.executable, "-c", code], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
base = f"http://127.0.0.1:{port}"
for _ in range(50):
    try: urllib.request.urlopen(base + "/login"); break
    except Exception: time.sleep(0.2)

PAGES = {
    None: [("login", "/login"), ("register", "/register"), ("forgot", "/forgot")],
    ("student.demo@sdu.edu.kz", "student123"): [("dashboard", "/dashboard"), ("courses", "/courses"), ("course", "/course/5"), ("lesson", "/material/23"), ("plan", "/plan"), ("recommendations", "/recommendations"),
        ("quizzes", "/quizzes"), ("quiz_take", "/quiz/1"), ("chat", "/chat"), ("notifications", "/notifications"),
        ("profile", "/profile"), ("material", "/material/5"), ("notification_settings", "/notifications/settings")],
    ("teacher@sdu.edu.kz", "teacher123"): [("instructor", "/instructor"), ("quiz_create", "/instructor/quiz"), ("analytics", "/instructor/analytics")],
    ("admin@sdu.edu.kz", "admin123"): [("admin_materials", "/admin/materials"), ("admin_users", "/admin/users")],
}
SIZES = {"laptop": (1280, 800), "phone": (390, 844), "small": (320, 640)}
report = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for creds, pages in PAGES.items():
        for size, (w, h) in SIZES.items():
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            pg = ctx.new_page()
            if creds:
                pg.goto(base + "/login"); pg.fill("input[name=email]", creds[0]); pg.fill("input[name=password]", creds[1])
                pg.click("form button:not([type=button])"); pg.wait_for_load_state()
                if "/login" in pg.url: raise SystemExit(f"Login failed for {creds[0]}: the check cannot run")
                if creds[0].startswith("student"):
                    pg.goto(base + "/plan")
                    if pg.locator("form[action='/plan/generate'] button").count() and not pg.locator(".week").count():
                        pg.click("form[action='/plan/generate'] button"); pg.wait_for_load_state()
            for name, url in pages:
                pg.goto(base + url); pg.wait_for_load_state()
                over = pg.evaluate("""() => { const W = document.documentElement.clientWidth; const bad = [];
                    document.querySelectorAll('body *').forEach(e => { const r = e.getBoundingClientRect();
                      if (r.width && r.right > W + 1 && getComputedStyle(e).position !== 'fixed') {
                        let p = e.parentElement, clipped = false;
                        while (p) { const o = getComputedStyle(p).overflowX; if (o === 'auto' || o === 'scroll' || o === 'hidden') { clipped = true; break; } p = p.parentElement; }
                        if (!clipped) bad.push(e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.split(' ')[0] : '')); } });
                    return {page: document.documentElement.scrollWidth - W, elements: [...new Set(bad)].slice(0, 8)}; }""")
                pg.screenshot(path=os.path.join(out, f"{name}_{size}.png"), full_page=True)
                report.append({"page": name, "size": size, "overflow_px": over["page"], "elements": over["elements"]})
            ctx.close()
    b.close()
srv.terminate()
json.dump(report, open(os.path.join(out, "overflow.json"), "w"), indent=1, ensure_ascii=False)
bad = [r for r in report if r["overflow_px"] > 0 or r["elements"]]
for r in report: print(f"{r['page']:22} {r['size']:6} overflow={r['overflow_px']:4}px {', '.join(r['elements'])}")
print(f"\n{len(report) - len(bad)} of {len(report)} page views fit the screen")
sys.exit(0 if not bad else 1)
