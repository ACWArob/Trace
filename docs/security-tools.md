# Security tools to evaluate for Trace

These are candidate local checks. The example commands assume the chosen tool is on your `PATH` and you are in the Trace repository root.

| Tool and what it checks | Example for Trace |
| --- | --- |
| **Bandit** flags common security mistakes in Python source, such as unsafe subprocess calls. [GitHub](https://github.com/PyCQA/bandit) | `bandit -r ./*.py api scripts` |
| **Semgrep Community Edition** applies security rules to Python and JavaScript source, including Trace’s browser code. [GitHub](https://github.com/semgrep/semgrep) | `semgrep scan --config p/default --metrics=off ./*.py ./*.js ./*.mjs api scripts` |
| **pip-audit** checks the Python dependencies declared for development and hosting against known advisories. [GitHub](https://github.com/pypa/pip-audit) | `pip-audit -r requirements.txt -r requirements-runtime.txt` |
| **OSV-Scanner** checks the npm dependency versions recorded in Trace’s lockfile against known advisories. [GitHub](https://github.com/google/osv-scanner) | `osv-scanner scan source --lockfile=package-lock.json` |
| **Gitleaks** looks for committed credentials in the history reachable from `HEAD` and can mask them in its output. [GitHub](https://github.com/gitleaks/gitleaks) | `gitleaks git --redact=100 --log-opts=HEAD .` |

**Run now:** `scripts/security_check.sh` runs Gitleaks (history and current files), pip-audit and npm audit. It exits non-zero if anything is found. The fake test token in `tests/test_photo_store.py` is listed in `.gitleaksignore`.
