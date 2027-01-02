"""Update check and What's New. Run:  python3 -I tests/test_updates.py"""
import importlib
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "app"))
import updates as U  # noqa: E402

FAILS, U.MIN_GAP = [], 0


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {extra}"))
    if not cond:
        FAILS.append(name)


def rel(n, body="- News", **kw):
    return dict({"tag_name": f"build-{n}", "html_url": f"https://github.com/rcodehub/App/releases/tag/build-{n}",
                 "published_at": f"2027-01-0{n % 9 + 1}T10:00:00Z", "body": body}, **kw)


def state(build, answer, enabled=True):
    def fetch():
        if isinstance(answer, Exception):
            raise answer
        return answer
    u = U.Updates("App", "rcodehub/App", build, lambda: enabled, "", fetch)
    u.check()
    return u.state()


LIST = [rel(10, "- ten"), rel(12, "- twelve"), rel(11, "- eleven"), rel(13, "- draft", draft=True),
        rel(14, "- pre", prerelease=True), {"tag_name": "v1"}, "junk"]
s = state("9", LIST)
check("newer build: told, with a link", s["available"] and s["latest"] == 12 and s["url"].endswith("build-12"), s)
check("releases newest first, drafts/pre-releases/other tags left out", [r["build"] for r in s["releases"]] == [12, 11, 10])
check("release date and notes kept", s["releases"][0]["date"] == "2027-01-04" and s["releases"][0]["notes"] == "- twelve")
check("same or older build: nothing", not state("12", LIST)["available"] and not state("13", LIST)["available"])
check("compared as numbers", state("9", [rel(10)])["available"] and not state("100", [rel(99)])["available"])
check("built by hand: never nags, still shows the newest", (lambda s: not s["available"] and s["latest"] == 12)(state("dev", LIST)))
check("switched off: nothing is shown", not state("9", LIST, enabled=False)["available"])
check("only links to this project on GitHub", state("9", [rel(10, html_url="https://evil.example/x")])["releases"][0]["url"]
      == "https://github.com/rcodehub/App/releases")
check("long notes are cut", len(state("9", [rel(10, "x" * 99999)])["releases"][0]["notes"]) == U.NOTES_MAX)
check("no release yet (404)", "published" in state("9", urllib.error.HTTPError("", 404, "", {}, None))["error"])
check("no build-N release yet", "published" in state("9", [{"tag_name": "v1"}])["error"])
for bad in (OSError("down"), ValueError("x"), {}, None, "x"):
    s = state("9", bad)
    check(f"no crash on {bad!r}", s["error"] and not s["available"])
calls = []
U.MIN_GAP = 20
u = U.Updates("App", "rcodehub/App", "9", lambda: True, "", lambda: calls.append(1) or LIST)
u.check(); u.check()
check("repeated clicks ask GitHub once", len(calls) == 1)
U.MIN_GAP = 0
u = U.Updates("App", "rcodehub/App", "9", lambda: True, "", lambda: LIST)
u.check(); u.fetch = lambda: (_ for _ in ()).throw(OSError("down")); u.check()
check("a failed check keeps the last known releases", u.state()["latest"] == 12 and u.state()["error"])

# --- the changelog in the image
d = tempfile.mkdtemp()
cl = os.path.join(d, "CHANGELOG.md")
with open(cl, "w") as f:
    f.write("# Changelog\n\nIntro text.\n\n### 2027-01-02\n- one\n  more\n\n### 2027-01-01\n- two\n\n### 2026-12-31\n- three\n\n### 2026-12-30\n- four\n")
c = U.changelog(cl)
check("changelog: newest 3 sections, intro left out", [x["title"] for x in c] == ["2027-01-02", "2027-01-01", "2026-12-31"]
      and c[0]["notes"] == "- one\n  more", c)
check("changelog missing: empty", U.changelog(os.path.join(d, "nope.md")) == [])
real = U.changelog(os.path.join(ROOT, "CHANGELOG.md"))
check("this app's CHANGELOG.md has sections", real and real[0]["title"][:2] == "20" and real[0]["notes"].startswith("- "), real[:1])
dockerfile = open(os.path.join(ROOT, "Dockerfile")).read()
check("the image carries CHANGELOG.md next to the app", "COPY CHANGELOG.md /app/CHANGELOG.md" in dockerfile)
check("CHANGELOG.md is not left out of the build", "CHANGELOG" not in open(os.path.join(ROOT, ".dockerignore")).read())

# --- switch file
sw = U.Switch(os.path.join(d, "updates.json"))
check("switch is on by default", sw() is True)
sw.set(False)
check("switch off is kept across restarts", U.Switch(os.path.join(d, "updates.json"))() is False)
with open(os.path.join(d, "bad.json"), "w") as f:
    f.write("[1")
check("a damaged switch file counts as on", U.Switch(os.path.join(d, "bad.json"))() is True)

# --- the API
os.environ.update(NO_SCHEDULER="1", DATA_DIR=tempfile.mkdtemp(prefix="upd-api-"), BUILD_NUMBER="9")
for k in ("UI_USERNAME", "UI_PASSWORD"):
    os.environ.pop(k, None)
for mod in ("settings", "engine", "main"):
    sys.modules.pop(mod, None)
m = importlib.import_module("main")
m.updates.fetch = lambda: LIST
c = m.app.test_client()
r = c.get("/api/updates").get_json()
check("api: not checked yet, own repository", r["checked"] is None and r["build"] == 9 and r["enabled"]
      and m.updates.repo.lower() == "rcodehub/" + os.path.basename(os.path.abspath(ROOT)).lower(), r)
check("api: the installed build's notes come from the bundled changelog", r["installed"] and r["installed"][0]["notes"])
r = c.post("/api/updates", json={"check": True}).get_json()
check("api: check now finds the newer build", r["available"] and r["latest"] == 12)
r = c.post("/api/updates", json={"enabled": False}).get_json()
check("api: switching off hides it and is saved", not r["available"] and not r["enabled"]
      and open(os.path.join(os.environ["DATA_DIR"], "updates.json")).read() == '{"enabled": false}')
check("api: bad values refused", c.post("/api/updates", json={"enabled": "no"}).status_code == 400
      and c.post("/api/updates", data="[1]", content_type="application/json").status_code == 400)
check("api: switching on again", c.post("/api/updates", json={"enabled": True}).get_json()["available"])
check("updates.js is served", c.get("/static/updates.js").status_code == 200)
page = c.get("/").get_data(as_text=True)
check("page loads updates.js and has the notice, dialog and settings",
      all(x in page for x in ('src="/static/updates.js"', 'id="updBanner"', 'id="dlgNews"', 'id="updEnabled"', 'id="btnUpd"')))

# --- updates.js (the browser part) with Node, if it is installed
node = shutil.which("node")
if node:
    js = r"""
const store = {}; global.localStorage = { getItem: (k) => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); } };
class E { constructor(t) { this.tag = t; this.kids = []; this.className = ""; } append(...k) { this.kids.push(...k); } }
global.document = { createElement: (t) => new E(t) }; global.window = global;
require(process.argv[1]);
const U = window.AppUpdates, out = [];
const txt = (e) => typeof e === "string" ? e : e.kids.map(txt).join("");
const tree = (e) => typeof e === "string" ? JSON.stringify(e) : e.tag + "(" + e.kids.map(tree).join(",") + ")";
const st = { build: 9, releases: [{ build: 12, notes: "### 2027-01-03\n- a\n- b", date: "d", url: "u" },
  { build: 11, notes: "### 2027-01-03\n- a", date: "d", url: "u" }, { build: 10, notes: "- c", date: "d", url: "u" }, { build: 9, notes: "- old" }],
  installed: [{ title: "2027-01-01", notes: "- inst" }] };
out.push(U.sections(st, "available").map((s) => s.title + ":" + s.notes).join("|"));
out.push(U.sections({ ...st, build: 12 }, "updated", 10).map((s) => s.title).join("|"));
out.push(U.sections({ ...st, build: 12 }, "updated", 12).map((s) => s.title).join("|"));
out.push(tree(U.render("- **bold** and `code` <b>x</b> [l](https://x.y) [j](javascript:alert(1))\n  continued\n### Head\ntext")));
out.push(String(U.lastSeen("t"))); U.markSeen("t", 12); out.push(String(U.lastSeen("t")));
out.push(String(U.hidden("t", 12))); U.hide("t", 12); out.push(String(U.hidden("t", 12)) + String(U.hidden("t", 13)));
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, "-e", js, os.path.join(ROOT, "app", "static", "updates.js")], capture_output=True, text=True)
    try:
        o = __import__("json").loads(r.stdout)
    except ValueError:
        o = [r.stderr] * 8
    check("js: newer builds newest first, lines shown once", o[0] == "Build 12:- a\n- b|Build 10:- c", o[0])
    check("js: after an update, the builds since the last visit (a build with nothing new is skipped)", o[1] == "Build 12", o[1])   # build 11 only repeated a line of 12
    check("js: nothing new from GitHub -> the bundled changelog", o[2] == "2027-01-01", o[2])
    check("js: markdown becomes elements; HTML stays text; only https links",
          "strong(\"bold\")" in o[3] and "code(\"code\")" in o[3] and " <b>x</b> " in o[3] and "b(" not in o[3].replace("sub(", "") and "a(\"l\")" in o[3]
          and "a(\"j\")" not in o[3] and "continued" in o[3] and "h4(\"Head\")" in o[3] and "p(\"text\")" in o[3], o[3])
    check("js: last seen build is remembered", o[4:6] == ["0", "12"], o[4:6])
    check("js: Not now hides only that build", o[6:8] == ["false", "truefalse"], o[6:8])
else:
    print("NOTE node is not installed: updates.js not checked")
print("\nALL PASSED" if not FAILS else f"\nFAILED: {FAILS}")
sys.exit(1 if FAILS else 0)
