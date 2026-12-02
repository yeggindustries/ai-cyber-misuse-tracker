"""Run every check in tests/ and exit non-zero if any fails: python tests/run_all.py

Each test_*.py file is a plain script (standard library only; the PDF checks also use the optional pypdf library and
are skipped without it). Each prints "N passed, M failed" and exits 1 on failure. They use dummy data and make no
network calls. A suite counts as failed if it exits non-zero, reports any failed checks, or prints no summary line.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

for stream in (sys.stdout, sys.stderr):  # the suites print non-ASCII; a Windows console may default to cp1252
    stream.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
SUMMARY = re.compile(r"^(\d+) passed, (\d+) failed", re.M)
env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
failed, skipped = [], []
for test in sorted(HERE.glob("test_*.py")):
    print(f"== {test.name}", flush=True)
    result = subprocess.run([sys.executable, str(test)], cwd=HERE.parent, env=env,
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    counts = SUMMARY.findall(result.stdout)
    if result.returncode or not counts or int(counts[-1][1]):
        failed.append(test.name)
    if "\nSKIP " in "\n" + result.stdout:
        skipped.append(test.name)
if skipped:
    print("\nSome checks were skipped (see SKIP lines): " + ", ".join(skipped))
print("\nAll checks passed." if not failed else "\nFailed: " + ", ".join(failed))
sys.exit(1 if failed else 0)
