#!/usr/bin/env python3
"""Fail when a catalog file is not strict JSON."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

FILES = (
    "AppMessages.json",
    "AndroidAppMessages.json",
    "AndroidBetaTesters.json",
)


def repo_root() -> Path:
    out = subprocess.check_output(
        ["git", "rev-parse", "--show-toplevel"], text=True
    )
    return Path(out.strip())


def load_text(root: Path, rev: str | None, path: str) -> str | None:
    if rev is None:
        file = root / path
        if not file.is_file():
            return None
        return file.read_text(encoding="utf-8")
    proc = subprocess.run(
        ["git", "show", f"{rev}:{path}"],
        cwd=root,
        capture_output=True,
    )
    if proc.returncode != 0:
        err = proc.stderr.decode()
        if "does not exist" in err or "exists on disk" in err:
            return None
        raise SystemExit(f"git show {rev}:{path} failed: {err.strip()}")
    return proc.stdout.decode()


def explain(path: str, text: str, err: json.JSONDecodeError) -> str:
    line_no = err.lineno or 1
    lines = text.splitlines()
    line = lines[line_no - 1] if 0 < line_no <= len(lines) else ""
    before = text[: err.pos].rstrip()
    trailing = "trailing comma" in err.msg.lower() or (
        err.msg.startswith("Expecting value") and before.endswith(",")
    )
    if trailing:
        return (
            f"{path}: trailing comma is not valid JSON (line {line_no}). "
            "Remove the comma after the previous value."
        )
    if err.msg.startswith("Expecting value") and re.search(r":\s*https?://", line):
        return (
            f"{path}: line {line_no} has an unquoted URL. "
            "Wrap the value in double quotes."
        )
    return (
        f"{path}: invalid JSON at line {line_no}, column {err.colno} ({err.msg}). "
        "Use strict JSON: double-quoted strings, no trailing commas, no comments."
    )


def check(root: Path, rev: str | None) -> list[str]:
    errors = []
    found = False
    for path in FILES:
        text = load_text(root, rev, path)
        if text is None:
            continue
        found = True
        try:
            json.loads(text)
        except json.JSONDecodeError as err:
            errors.append(explain(path, text, err))
    if not found:
        where = rev or "the working tree"
        errors.append(f"No catalog JSON files found at {where}.")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--rev",
        help="Git revision to read. Defaults to the working tree.",
    )
    args = parser.parse_args()
    root = repo_root()
    errors = check(root, args.rev)
    if errors:
        print("\n".join(errors))
        return 1
    # The Catalog JSON workflow runs this script on every pull request, so the
    # review campaign sync check runs here too, without a workflow change.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import check_review_campaign_sync

    campaign_errors = check_review_campaign_sync.check(root, args.rev)
    if campaign_errors:
        print("\n".join(campaign_errors))
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
