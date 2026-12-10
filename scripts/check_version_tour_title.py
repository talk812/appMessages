#!/usr/bin/env python3
"""Fail when a versionTour title's version number is not latestVersion."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

FILES = ("AppMessages.json", "AndroidAppMessages.json")
VERSION_TOKEN = re.compile(r"(?<![\d.])\d+(?:\.\d+)+(?![\d.])")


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


def mismatched_versions(text: str, version: str) -> list[str]:
    return [
        match.group(0)
        for match in VERSION_TOKEN.finditer(text)
        if match.group(0) != version
    ]


def require_title(path: str, where: str, text, version: str) -> list[str]:
    if not isinstance(text, str):
        return []
    wrong = mismatched_versions(text, version)
    if not wrong:
        return []
    found = ", ".join(repr(item) for item in wrong)
    return [
        f"{path}: {where} contains version {found} but latestVersion is {version!r} "
        f"(found {text!r}). Put {version!r} in the title, not a shorter number."
    ]


def check_data(path: str, data: dict) -> list[str]:
    tour = data.get("versionTour")
    if tour is None:
        return []
    if not isinstance(tour, dict):
        return [f"{path}: versionTour must be an object with latestVersion and title."]
    version = tour.get("latestVersion")
    if not isinstance(version, str) or not version.strip():
        return [
            f"{path}: versionTour.latestVersion must be a non-empty string "
            f"(found {version!r})."
        ]
    errors = require_title(path, "versionTour.title", tour.get("title"), version)
    titles = tour.get("titleI18n")
    if isinstance(titles, dict):
        for lang, text in titles.items():
            errors.extend(
                require_title(path, f"versionTour.titleI18n.{lang}", text, version)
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
                f"{path}: cannot check versionTour titles because the file is not "
                f"valid JSON ({err.msg} at line {err.lineno}). Fix the JSON syntax first."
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
