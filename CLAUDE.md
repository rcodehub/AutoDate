# AutoDate - notes for developers and Claude

- Publishing: pushing `main` runs `.github/workflows/docker.yml`: `test` (every `tests/test_*.py`), `publish` (image to ghcr.io, and to Docker Hub when the DOCKERHUB_* secrets exist), `scan` and `release` (GitHub release `build-N` with `unraid-template.xml`, pulled by rcodehub/Unraid-CA-Apps).
- **Security scan:** the `scan` job runs Trivy on the image just pushed (`ghcr.io/rcodehub/autodate:sha-<commit>`), fixable CRITICAL/HIGH/MEDIUM only, report only (never fails the publish). Findings: the run summary and the repository's Security tab (category `trivy-image`). It has no secrets.
- **Pinning rule:** `aquasecurity/trivy-action` is always referenced by a full 40-character commit SHA with the version in a comment, never by a tag (its tags were rewritten to malware in March 2026). Before moving to a newer release, check with `git ls-remote` that the tag's commit is on trivy-action's `master` and dated after March 2026. `tests/test_workflows.py` fails on anything else; Dependabot (`.github/dependabot.yml`) proposes SHA updates.
- The image removes pip after installing the app's packages (nothing installs at runtime); the build fails if pip is still there.
- Shared rules with the sibling apps (AutoExtract, AutoCompress, AutoDate): keep generic features in step; the shared part of `app/static/styles.css` is byte-identical in all three.
