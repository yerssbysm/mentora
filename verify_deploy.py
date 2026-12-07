"""US21: compare the deployed system with the local, tested code.
Usage:  python verify_deploy.py https://your-app.example.com
Checks (QA sheet US21):
  1. /healthz answers 200: the app started and its database is reachable;
  2. the code fingerprint on the server equals the fingerprint of this folder (same, tested version);
  3. the login page opens from this (outside) network;
  4. a test account can sign in (demo student by default; change with --email / --password).
Exit code 0 = all checks pass, 1 = something differs (the output says what).
"""
import argparse, http.cookiejar, json, os, re, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))


def local_fingerprint():
    # only the fingerprint function is needed: read it without starting anything
    src = open(os.path.join(HERE, "app.py"), encoding="utf-8").read()
    ns = {"os": os, "BASE": HERE}
    start = src.index("def code_fingerprint"); end = src.index("CODE_HASH = code_fingerprint()")
    exec(src[start:end], ns)
    return ns["code_fingerprint"]()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url"); ap.add_argument("--email", default="student.demo@sdu.edu.kz"); ap.add_argument("--password", default="student123")
    a = ap.parse_args(); base = a.url.rstrip("/")
    jar = http.cookiejar.CookieJar(); opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    results = []

    def check(name, ok, detail=""):
        results.append(ok); print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))

    try:
        t0 = time.perf_counter(); r = opener.open(base + "/healthz", timeout=20); ms = round(1000 * (time.perf_counter() - t0))
        health = json.loads(r.read().decode()); ok = r.status == 200 and health.get("status") == "ok"
    except Exception as e:
        health, ok, ms = {}, False, None; print("     ", e)
    check("Server is up and its database answers (/healthz)", ok, f"{ms} ms, {health.get('users', '?')} users, {health.get('materials', '?')} materials" if ok else "")
    mine = local_fingerprint()
    check("Server runs the same code as this tested folder", health.get("code") == mine, f"server {health.get('code')} / local {mine}")
    try:
        page = opener.open(base + "/login", timeout=20).read().decode()
        check("Login page opens from this network", 'name="password"' in page)
        data = urllib.parse.urlencode({"email": a.email, "password": a.password}).encode()
        r = opener.open(base + "/login", data=data, timeout=20)
        check(f"Test account {a.email} can sign in", not r.geturl().rstrip("/").endswith("/login"), r.geturl())
    except Exception as e:
        check("Login page opens from this network", False, str(e))
    print(f"\n{sum(results)} of {len(results)} deployment checks pass")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
