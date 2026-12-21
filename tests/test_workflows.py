"""Workflow rules: aquasecurity/trivy-action may only be referenced by a full 40-character commit SHA
(its tags were rewritten to malware in March 2026). Run: python3 -I tests/test_workflows.py"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = os.path.join(ROOT, ".github", "workflows")
failures, refs = [], 0
for name in sorted(os.listdir(WF)):
    if not name.endswith((".yml", ".yaml")):
        continue
    for n, line in enumerate(open(os.path.join(WF, name), encoding="utf-8"), 1):
        code = line.split("#", 1)[0]
        for m in re.finditer(r"aquasecurity/trivy-action(@\S*)?", code):
            refs += 1
            ref = (m.group(1) or "@")[1:]
            if not re.fullmatch(r"[0-9a-f]{40}", ref):
                failures.append(f"{name}:{n}: trivy-action must be pinned to a 40-character commit SHA, not '{ref or '(nothing)'}'")
if refs == 0:
    failures.append("no aquasecurity/trivy-action reference found - the scan job is missing")
for f in failures:
    print("FAIL", f)
print(f"checked {refs} trivy-action reference(s)")
if failures:
    sys.exit(1)
print("ALL PASSED")
