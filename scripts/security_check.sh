#!/usr/bin/env bash
# Look for leaked keys and vulnerable packages. Prints rule names and file paths, never key values.
# Needs gitleaks (brew install gitleaks) and pip-audit (uv tool install pip-audit).
#   scripts/security_check.sh
set -uo pipefail
cd "$(dirname "$0")/.."
status=0
echo "== Leaked keys in git history (all branches; known test values are in .gitleaksignore)"
gitleaks git --redact=100 --no-banner --log-opts="--all" . || status=1
echo "== Leaked keys in files git would commit"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
git ls-files -co --exclude-standard -z | rsync -a --from0 --files-from=- . "$tmp/"
cp .gitleaksignore "$tmp/" 2>/dev/null
(cd "$tmp" && gitleaks dir --redact=100 --no-banner .) || status=1
echo "== Vulnerable Python packages (what the live site installs)"
.venv/bin/python -m pip install -q -r requirements-runtime.txt && pip-audit --path .venv/lib/python3*/site-packages || status=1  # -r crashes in a temp venv on this Mac
echo "== Vulnerable npm packages"
npm audit --omit=dev || status=1
exit $status
