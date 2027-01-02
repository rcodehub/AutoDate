"""Tells about newer published builds and what changed in them. It only tells; nothing is ever installed from here.

Shared by AutoExtract, AutoCompress, AutoDate and AutoLAME: keep this file identical in all four (the app
passes its own name and repository). Builds are the GitHub releases named build-N that the publish workflow
creates; their text is the newest section of CHANGELOG.md. The image also carries its own CHANGELOG.md, so
"What's New" for the installed build works without internet."""
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

EVERY = 12 * 3600
RETRY = 3600                # after a failed check
MIN_GAP = 20                # "Check now" pressed again and again asks GitHub only once
KEEP = 30                   # releases kept (newest first); older ones are not shown
NOTES_MAX = 4000            # characters of text per release
TAG = re.compile(r"build-(\d{1,9})")


def _fetch(repo, app):
    url = f"https://api.github.com/repos/{repo}/releases?per_page={KEEP}"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": app})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read(4 << 20))


def changelog(path, sections=3):
    """The newest sections of a CHANGELOG.md ('### <title>' followed by its lines), newest first."""
    out = []
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read(1 << 20)
    except OSError:
        return out
    cur = None
    for line in text.splitlines():
        if line.startswith("### "):
            if len(out) >= sections:
                break
            cur = {"title": line[4:].strip()[:80], "notes": ""}
            out.append(cur)
        elif line.startswith("#"):
            cur = None                       # '# Changelog' and other headings end a section
        elif cur is not None and len(cur["notes"]) < NOTES_MAX:
            cur["notes"] += line + "\n"
    for s in out:
        s["notes"] = s["notes"].strip()[:NOTES_MAX]
    return out


class Switch:
    """The on/off setting for automatic checks, kept in its own file (<data>/updates.json) for apps whose
    settings have no place for it. On unless switched off."""

    def __init__(self, path):
        self.path, self.lock = path, threading.Lock()
        try:
            with open(path, encoding="utf-8") as f:
                self.on = json.load(f).get("enabled") is not False
        except (OSError, ValueError, AttributeError):
            self.on = True

    def __call__(self):
        return self.on

    def set(self, on):
        with self.lock:
            self.on = bool(on)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"enabled": self.on}, f)
            os.chmod(tmp, 0o644)
            os.replace(tmp, self.path)


class Updates(threading.Thread):
    def __init__(self, app, repo, build, enabled, changelog_path="", fetch=None):
        super().__init__(daemon=True)
        self.app, self.repo = app, repo
        self.page = f"https://github.com/{repo}/releases"
        self.build = int(build) if str(build).isdigit() else 0    # 0: built by hand, there is nothing to compare
        self.enabled = enabled
        self.fetch = fetch or (lambda: _fetch(repo, app))
        self.local = changelog(changelog_path) if changelog_path else []
        self.lock = threading.Lock()
        self.releases, self.checked, self.error, self.tried = [], None, "", 0.0

    def _release(self, d):
        if not isinstance(d, dict) or d.get("draft") or d.get("prerelease"):
            return None
        m = TAG.fullmatch(str(d.get("tag_name") or ""))
        if not m:
            return None
        url = str(d.get("html_url") or "")
        return {"build": int(m.group(1)), "date": str(d.get("published_at") or "")[:10],
                "url": url if url.startswith(f"https://github.com/{self.repo}/") else self.page,
                "notes": str(d.get("body") or "")[:NOTES_MAX]}

    def check(self):
        with self.lock:
            if time.time() - self.tried < MIN_GAP:
                return
            self.tried = time.time()
            try:
                d = self.fetch()
                if not isinstance(d, list):
                    raise ValueError("unexpected answer")
                rel = sorted((r for r in map(self._release, d) if r), key=lambda r: -r["build"])[:KEEP]
                if not rel:
                    raise LookupError("no builds")
                self.releases, self.checked, self.error = rel, time.time(), ""
            except LookupError:
                self.error = "No build has been published yet."
            except urllib.error.HTTPError as e:
                self.error = "No build has been published yet." if e.code == 404 else f"GitHub answered with error {e.code}."
            except Exception:  # noqa: BLE001 - no internet, a blocked address, an odd answer: try again later
                self.error = "GitHub could not be reached."

    def state(self):
        latest = self.releases[0] if self.releases else None
        on = bool(self.enabled())
        return {"build": self.build, "enabled": on, "latest": latest["build"] if latest else 0,
                "available": bool(on and self.build and latest and latest["build"] > self.build),
                "url": latest["url"] if latest else self.page, "page": self.page,
                "releases": self.releases, "installed": self.local,
                "checked": self.checked, "error": self.error}

    def run(self):
        while True:
            if self.enabled() and time.time() - self.tried >= (RETRY if self.error else EVERY):
                self.check()
            time.sleep(30)
