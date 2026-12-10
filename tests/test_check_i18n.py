#!/usr/bin/env python3
"""Prove the translation check against a message published without zh."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts" / "check_i18n.py"
BUG = "4fad561d72be0857fb4db17a015c15ee8325b98f"
FIX = "b99a24374d2b3db5062bc4fc6e7c3613cb0ba042"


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
    if (
        code == 0
        or "20261201-community-summary" not in out
        or "add zh" not in out
    ):
        failures.append(("4fad561 should fail", code, out))

    code, out = run("--rev", FIX)
    if code != 0 or out.strip() != "ok":
        failures.append(("b99a243 should pass", code, out))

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
