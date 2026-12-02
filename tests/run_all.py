"""Run every check in tests/ and exit non-zero if any fails: python tests/run_all.py

Each test_*.py file is a plain script (standard library only, plus pypdf for the PDF checks) that prints
"N passed, M failed" and exits 1 on failure. They use dummy data and make no network calls.
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
failed = []
for test in sorted(HERE.glob("test_*.py")):
    print(f"== {test.name}", flush=True)
    result = subprocess.run([sys.executable, str(test)], cwd=HERE.parent, env=env)
    if result.returncode:
        failed.append(test.name)
print("\nAll checks passed." if not failed else "\nFailed: " + ", ".join(failed))
sys.exit(1 if failed else 0)
