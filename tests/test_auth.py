"""Login checks. Run:  python3 -I tests/test_auth.py"""
import importlib
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "app"))
FAILS = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if extra and not cond else ""))
    if not cond:
        FAILS.append(name)


def load_app(**env):
    for k in ("UI_USERNAME", "UI_PASSWORD"):
        os.environ.pop(k, None)
    os.environ.update(env, NO_SCHEDULER="1", DATA_DIR=tempfile.mkdtemp(prefix="ad-auth-"))
    for m in ("settings", "engine", "main"):
        sys.modules.pop(m, None)
    return importlib.import_module("main")


# --- login enabled
m = load_app(UI_USERNAME="Justin", UI_PASSWORD="p@ss w0rd:with/odd$chars")
c = m.app.test_client()
check("page redirects to /login", c.get("/").status_code == 302 and c.get("/").headers["Location"].endswith("/login"))
r = c.get("/api/status")
check("api returns 401 json", r.status_code == 401 and r.get_json().get("login") is True)
check("health is open", c.get("/health").status_code == 200)
check("login page is open", c.get("/login").status_code == 200)
check("theme.js and styles.css are open (the login page uses them)", c.get("/static/theme.js").status_code == 200 and c.get("/static/styles.css").status_code == 200)
r = c.post("/login", data={"username": "Justin", "password": "wrong"})
check("wrong password rejected", r.status_code == 302 and "e=bad" in r.headers["Location"])
r = c.post("/login", data={"username": "Justin", "password": "p@ss w0rd:with/odd$chars"})
check("right password accepted", r.status_code == 302 and r.headers["Location"].endswith("/") and c.get("/api/status").status_code == 200)
r = c.get("/api/ui/look")
check("look is readable without a login and holds only look fields", m.app.test_client().get("/api/ui/look").status_code == 200
      and set(m.app.test_client().get("/api/ui/look").get_json()["ui"]) == set(m.UI_DEFAULTS))
check("the rest of /api/ui still needs a login", m.app.test_client().get("/api/ui").status_code == 401)
check("settings api works when logged in", c.get("/api/settings").get_json()["auth_enabled"] is True)
c.get("/logout")
check("logout locks it again", c.get("/api/status").status_code == 401)
r = c.post("/login", data={"username": "  jUSTIN ", "password": "p@ss w0rd:with/odd$chars"})
check("username is case-insensitive and trimmed", c.get("/api/status").status_code == 200)
import base64
h = {"Authorization": "Basic " + base64.b64encode(b"Justin:p@ss w0rd:with/odd$chars").decode()}
check("basic auth still works for scripts", m.app.test_client().get("/api/status", headers=h).status_code == 200)
# basic auth shares the lockout counter and is logged without control characters
import io
import contextlib
bad = lambda u, p="x": {"Authorization": "Basic " + base64.b64encode(f"{u}:{p}".encode()).decode()}
m._fails.clear()
cb = m.app.test_client()
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    for _ in range(8):
        r = cb.get("/api/status", headers=bad("evil\r\n[auth] fake line\x1b[2J"))
check("basic auth failure is rejected", r.status_code == 401)
log = buf.getvalue()
check("basic auth failures are logged", log.count("failed basic auth") == 8, log)
check("control characters are stripped from the logged name", "\r" not in log and "\x1b" not in log
      and all(l.startswith("[auth]") for l in log.splitlines()), repr(log))
r = cb.get("/api/status", headers=h)
check("basic auth is refused while locked out, even with the right password", r.status_code == 429)
check("login form is locked out too (same counter)", "e=locked" in cb.post("/login", data={"username": "Justin", "password": "p@ss w0rd:with/odd$chars"}).headers["Location"])
m._fails.clear()
check("lockout cleared: right password works again", m.app.test_client().get("/api/status", headers=h).status_code == 200)
m._fails["9.9.9.9"] = [0.0]
m._locked("1.1.1.1")
check("old entries are pruned from the failure table", "9.9.9.9" not in m._fails, m._fails)
c2 = m.app.test_client()
for _ in range(8):
    c2.post("/login", data={"username": "x", "password": "y"})
r = c2.post("/login", data={"username": "Justin", "password": "p@ss w0rd:with/odd$chars"})
check("lockout after repeated failures", "e=locked" in r.headers["Location"] and c2.get("/api/status").status_code == 401)

# --- behind Tailscale Serve/Funnel every visitor arrives from 127.0.0.1 with X-Forwarded-For
m._fails.clear()
def via_serve(client_addr):
    return m.app.test_client(), {"REMOTE_ADDR": "127.0.0.1"}, {"X-Forwarded-For": client_addr}
cs, env, hdr = via_serve("100.64.0.7")
for _ in range(8):
    cs.post("/login", data={"username": "x", "password": "y"}, environ_base=env, headers=hdr)
check("serve: the failing tailnet device is locked out", "e=locked" in cs.post("/login", data={"username": "x", "password": "y"}, environ_base=env, headers=hdr).headers["Location"])
check("serve: the lockout is keyed by the forwarded address", "100.64.0.7" in m._fails and "127.0.0.1" not in m._fails, list(m._fails))
co, env2, hdr2 = via_serve("100.64.0.8")
r = co.post("/login", data={"username": "Justin", "password": "p@ss w0rd:with/odd$chars"}, environ_base=env2, headers=hdr2)
check("serve: another device can still log in", "e=locked" not in r.headers["Location"] and co.get("/api/status", environ_base=env2, headers=hdr2).status_code == 200)
check("serve: only the last X-Forwarded-For entry counts (a client can't pick its own key)",
      m.app.test_request_context("/", environ_base={"REMOTE_ADDR": "::1"}, headers={"X-Forwarded-For": "1.2.3.4, 100.64.0.9"}).__enter__() is not None and m.client_ip() == "100.64.0.9")
with m.app.test_request_context("/", environ_base={"REMOTE_ADDR": "192.168.1.50"}, headers={"X-Forwarded-For": "100.64.0.9"}):
    check("a LAN client can't fake its address with X-Forwarded-For", m.client_ip() == "192.168.1.50")
with m.app.test_request_context("/", environ_base={"REMOTE_ADDR": "127.0.0.1"}):
    check("loopback without the header stays 127.0.0.1", m.client_ip() == "127.0.0.1")
r = cs.get("/login", environ_base=env, headers={**hdr, "X-Forwarded-Proto": "https", "Host": "autoapp.tail1234.ts.net"})
check("serve: pages answer under the tailnet name", r.status_code == 200)
r = m.app.test_client().get("/", environ_base=env, headers={**hdr, "Host": "autoapp.tail1234.ts.net"})
check("serve: redirects stay relative (no LAN address in Location)", r.status_code == 302 and r.headers["Location"].startswith("/login"), r.headers.get("Location"))
m._fails.clear()

# --- blank username falls back to admin
m = load_app(UI_USERNAME="", UI_PASSWORD="secret")
c = m.app.test_client()
c.post("/login", data={"username": "admin", "password": "secret"})
check("blank UI_USERNAME falls back to admin", c.get("/api/status").status_code == 200)

# --- no password = open
m = load_app()
c = m.app.test_client()
check("no password: UI open", c.get("/api/status").status_code == 200 and c.get("/login").status_code == 302)


# --- a changed password or user name signs everyone out (the session carries a keyed hash of both)
m = load_app(UI_USERNAME="", UI_PASSWORD="secret")
c = m.app.test_client()
c.post("/login", data={"username": "admin", "password": "secret"})
keep = open(os.path.join(os.environ["DATA_DIR"], "secret.key")).read()
NAME = m.app.config["SESSION_COOKIE_NAME"]
cookie = c.get_cookie(NAME).value
for env, ok in (({"UI_PASSWORD": "secret"}, True), ({"UI_PASSWORD": "secret", "UI_USERNAME": "ADMIN"}, True),
                ({"UI_PASSWORD": "new"}, False), ({"UI_PASSWORD": "secret", "UI_USERNAME": "other"}, False)):
    m = load_app(**env)
    m.app.secret_key = keep                                       # the same app data folder
    c = m.app.test_client()
    c.set_cookie(NAME, cookie)
    check(f"old sign-in after a restart with {sorted(env.items())}: {'kept' if ok else 'ended'}",
          (c.get("/api/status").status_code == 200) is ok)
    check(f"  ... and the login page agrees ({'kept' if ok else 'ended'})",
          (c.get("/login").status_code == 302) is ok)
m = load_app(UI_PASSWORD="x")
m.app.secret_key = keep
with m.app.test_client() as c:
    with c.session_transaction() as old:
        old["ok"] = True                                          # a cookie from before this check existed
    check("sign-ins from older builds are not accepted", c.get("/api/status").status_code == 401)
    r = c.get("/login")
    check("protective headers", r.headers.get("X-Content-Type-Options") == "nosniff"
          and r.headers.get("X-Frame-Options") == "SAMEORIGIN" and r.headers.get("Referrer-Policy") == "same-origin", dict(r.headers))
    check("the login page's files are open", all(c.get(f).status_code == 200 for f in ("/static/theme.js", "/static/styles.css")))

print("\nALL PASSED" if not FAILS else f"\nFAILED: {FAILS}")
sys.exit(1 if FAILS else 0)
