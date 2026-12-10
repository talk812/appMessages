#!/usr/bin/env python3
"""Fail when an inbox imageURL points at an SVG."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

FILES = ("AppMessages.json", "AndroidAppMessages.json")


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


def is_svg(url: str) -> bool:
    bare = url.split("#", 1)[0].split("?", 1)[0]
    return bare.lower().endswith(".svg")


def check_data(path: str, data: dict) -> list[str]:
    errors = []
    for message in data.get("messages") or []:
        if not isinstance(message, dict):
            continue
        url = message.get("imageURL")
        if not isinstance(url, str) or not is_svg(url):
            continue
        message_id = message.get("id", "?")
        errors.append(
            f"{path}: message {message_id!r} imageURL points at an SVG ({url}). "
            "Point imageURL at a PNG or JPG instead."
        )
    return errors


def check(root: Path, rev: str | None) -> list[str]:
    errors = []
    for path in FILES:
        text = load_text(root, rev, path)
        if text is None:
            continue
        try:
            data = json.loads(text)
        except json.JSONDecodeError as err:
            errors.append(
                f"{path}: cannot check image URLs because the file is not valid "
                f"JSON ({err.msg} at line {err.lineno}). Fix the JSON syntax first."
            )
            continue
        if isinstance(data, dict):
            errors.extend(check_data(path, data))
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rev", help="Git revision to read. Defaults to the working tree.")
    args = parser.parse_args()
    errors = check(repo_root(), args.rev)
    if errors:
        print("\n".join(errors))
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
