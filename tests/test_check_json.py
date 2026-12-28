#!/usr/bin/env python3
"""Prove the JSON check against catalog commits that did not parse, and the campaign sync check it also runs."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts" / "check_json.py"
TRAILING_COMMA = "2e87e0c7613c50c539c8a767f407257110540bba"
UNQUOTED_URL = "c766503704710fb48e5793ba2ae2e6a2ee9c77b7"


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

    code, out = run("--rev", TRAILING_COMMA)
    if code == 0 or "trailing comma" not in out or "Remove the comma" not in out:
        failures.append(("trailing comma commit should fail", code, out))

    code, out = run("--rev", UNQUOTED_URL)
    if code == 0 or "unquoted URL" not in out or "double quotes" not in out:
        failures.append(("unquoted URL commit should fail", code, out))

    code, out = run()
    if code != 0 or out.strip() != "ok":
        failures.append(("working tree should pass", code, out))

    # check_json.py also runs the review campaign sync check (PR #32 / #33).
    code, out = run("--rev", "c588cd23")
    if code != 1 or "reviewCampaignV2 differs" not in out:
        failures.append(("PR #32 campaign divergence should fail", code, out))

    code, out = run("--rev", "7edc55cc")
    if code != 0 or out.strip() != "ok":
        failures.append(("PR #33 synced campaign should pass", code, out))

    if failures:
        for name, code, out in failures:
            print(f"FAIL {name} (exit {code})\n{out}")
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
