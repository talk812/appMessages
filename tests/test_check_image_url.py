#!/usr/bin/env python3
"""Prove the image check against the SVG inbox image."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts" / "check_image_url.py"
BUG = "3ebfd0cc41dbb201fdf34d6dda9d71a5e81d781d"
FIX = "4fc9657db35f0ca48b07ac12fa01bb180d075498"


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
    if code == 0 or ".svg" not in out or "PNG or JPG" not in out:
        failures.append(("3ebfd0c should fail", code, out))

    code, out = run("--rev", FIX)
    if code != 0 or out.strip() != "ok":
        failures.append(("4fc9657 should pass", code, out))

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
