#!/usr/bin/env python3
"""Prove the versionTour title check against a dropped patch number."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts" / "check_version_tour_title.py"
BUG = "7fd4f686610fe44dd89ca57eeeb52328cb10d2fc"
FIX = "fe523f0266102aea72e58ae2f11ffadc443ecc35"


def run(*args: str) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(CHECK), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    return proc.returncode, proc.stdout + proc.stderr


def main() -> int:
    failures = []

    code, out = run("--rev", BUG)
    if code == 0 or "1.3.1" not in out or "Kwhit 1.3 更新" not in out:
        failures.append(("7fd4f68 should fail", code, out))

    code, out = run("--rev", FIX)
    if code != 0 or out.strip() != "ok":
        failures.append(("fe523f0 should pass", code, out))

    code, out = run()
    if code != 0 or out.strip() != "ok":
        failures.append(("working tree should pass", code, out))

    if failures:
        for name, code, out in failures:
            print(f"FAIL {name} (exit {code})\n{out}")
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
