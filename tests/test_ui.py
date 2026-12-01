"""Look and feel (/api/ui) checks. Run:  python3 -I tests/test_ui.py"""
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


for k in ("UI_USERNAME", "UI_PASSWORD"):
    os.environ.pop(k, None)
os.environ.update(NO_SCHEDULER="1", DATA_DIR=tempfile.mkdtemp(prefix="ad-ui-"))
for m in ("settings", "engine", "main"):
    sys.modules.pop(m, None)
main = importlib.import_module("main")
c = main.app.test_client()

check("default style is classic", c.get("/api/ui").get_json()["ui"]["style"] == "classic")
for st in ("console", "cockpit", "editorial", "classic"):
    r = c.post("/api/ui", json={"style": st})
    check(f"style {st} is accepted and saved", r.status_code == 200 and r.get_json()["ui"]["style"] == st
          and c.get("/api/ui").get_json()["ui"]["style"] == st)
c.post("/api/ui", json={"style": "console"})
r = c.post("/api/ui", json={"style": "neon"})
check("unknown style is rejected (keeps the default)", r.get_json()["ui"]["style"] == "classic", r.get_json())
r = c.post("/api/ui", json={"style": ["console"]})
check("non-string style is rejected", r.get_json()["ui"]["style"] == "classic")
check("other keys still work next to style", c.post("/api/ui", json={"style": "cockpit", "radius": 4, "theme": "nord"}).get_json()["ui"]
      == {**c.get("/api/ui").get_json()["ui"], "style": "cockpit", "radius": 4, "theme": "nord"})
for f in ("styles.css", "theme.js", "index.html", "login.html"):
    check(f"/static/{f} is served", c.get("/static/" + f).status_code == 200)
check("index.html and login.html link styles.css",
      all(b"/static/styles.css" in c.get("/static/" + p).data for p in ("index.html", "login.html")))

print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
sys.exit(1 if FAILS else 0)
