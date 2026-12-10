#!/usr/bin/env python3
"""Prove the version check against a message added without a version bump."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts" / "check_catalog_version.py"
BUG = "3ebfd0cc41dbb201fdf34d6dda9d71a5e81d781d"
BUG_PARENT = "9b317d26a9bff623a4d55fb51d4b3962bda7f725"
FIX = "785e92efec302628921a4ab87d32cf41c27a7b52"
CURRENT = "192af4d"
CURRENT_PARENT = "3b3af1a"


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

    code, out = run("--rev", BUG, "--base", BUG_PARENT)
    if code == 0 or "still 22" not in out or "Increment version" not in out:
        failures.append(("3ebfd0c should fail", code, out))

    code, out = run("--rev", FIX, "--base", BUG_PARENT)
    if code != 0 or out.strip() != "ok":
        failures.append(("785e92e vs pre-bug parent should pass", code, out))

    code, out = run("--rev", FIX, "--base", BUG)
    if code != 0 or out.strip() != "ok":
        failures.append(("version-only bump should pass", code, out))

    code, out = run("--rev", CURRENT, "--base", CURRENT_PARENT)
    if code != 0 or out.strip() != "ok":
        failures.append(("current main should pass", code, out))

    if failures:
        for name, code, out in failures:
            print(f"FAIL {name} (exit {code})\n{out}")
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
