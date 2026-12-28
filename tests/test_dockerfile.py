"""The image's start command must survive Unraid's "Use Tailscale" option.

Unraid joins the image's Entrypoint and Cmd into strings (ORG_ENTRYPOINT / ORG_CMD) and the hook runs
`eval "exec ${ORG_ENTRYPOINT} ${ORG_CMD}"`. A word with a space in it (sh -c "...") is split apart again,
and the container exits at once. This test does exactly that and checks the app's start script is what runs.
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAILS = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  {extra}"))
    if not cond:
        FAILS.append(name)


text = open(os.path.join(ROOT, "Dockerfile")).read()


def instr(name):
    m = re.findall(r"^" + name + r"\s+(\[.*\])\s*$", text, re.M)
    return json.loads(m[-1]) if m else []


cmd, entry = instr("CMD"), instr("ENTRYPOINT")
check("CMD is in JSON form", bool(cmd), cmd)
check("no word of ENTRYPOINT/CMD contains a space or quote (they are re-split by eval)",
      not any(re.search(r"[\s'\"]", w) for w in entry + cmd), entry + cmd)

# run it the way the hook does, with the shell replaced by a recorder
rec = subprocess.run(["sh", "-c", 'ORG_ENTRYPOINT="$1"; ORG_CMD="$2"; eval "set -- ${ORG_ENTRYPOINT} ${ORG_CMD}"; '
                      'printf "%s\\n" "$@"', "x", " ".join(entry), " ".join(cmd)], capture_output=True, text=True)
words = rec.stdout.split()
check("after the Tailscale hook's eval the command is unchanged", words == entry + cmd, (words, entry + cmd))
check("it runs the app's start script", "/app/start.sh" in words, words)

start = open(os.path.join(ROOT, "app", "start.sh")).read()
check("start.sh starts waitress with exec on PORT (default 8080)",
      "exec waitress-serve --listen=0.0.0.0:${PORT:-8080}" in start and "main:app" in start)
check("start.sh trusts only the in-container proxy (Tailscale Serve) for X-Forwarded-For",
      "--trusted-proxy=127.0.0.1" in start and "x-forwarded-for" in start and "--trusted-proxy=*" not in start)
check("start.sh has Unix line endings", "\r" not in start)
r = subprocess.run(["sh", "-n", os.path.join(ROOT, "app", "start.sh")], capture_output=True, text=True)
check("start.sh is valid sh", r.returncode == 0, r.stderr)

print("\nALL PASSED" if not FAILS else f"\nFAILED: {FAILS}")
sys.exit(1 if FAILS else 0)
