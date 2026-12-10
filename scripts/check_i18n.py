#!/usr/bin/env python3
"""Fail when a translation object is missing zh, en, or ja."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

FILES = ("AppMessages.json", "AndroidAppMessages.json")
LANGUAGES = ("zh", "en", "ja")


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


def check_object(path: str, where: str, value) -> list[str]:
    if not isinstance(value, dict):
        return [
            f"{path}: {where} must be an object with exactly zh, en, and ja "
            f"(found {type(value).__name__})."
        ]
    found = ", ".join(sorted(value)) or "no languages"
    missing = [lang for lang in LANGUAGES if lang not in value]
    extra = sorted(set(value) - set(LANGUAGES))
    errors = []
    if missing or extra:
        detail = []
        if missing:
            detail.append("add " + ", ".join(missing))
        if extra:
            detail.append("remove " + ", ".join(extra))
        errors.append(
            f"{path}: {where} must contain exactly zh, en, and ja "
            f"(found {found}); {'; '.join(detail)}."
        )
    for lang in LANGUAGES:
        if lang not in value:
            continue
        text = value[lang]
        if not isinstance(text, str) or not text.strip():
            errors.append(f"{path}: {where}.{lang} must be a non-empty string.")
    return errors


def check_data(path: str, data: dict) -> list[str]:
    errors = []
    for message in data.get("messages") or []:
        if not isinstance(message, dict):
            continue
        message_id = message.get("id", "?")
        for field in ("titleI18n", "bodyI18n"):
            if message.get(field) is None:
                continue
            errors.extend(
                check_object(
                    path,
                    f'message {message_id!r} {field}',
                    message[field],
                )
            )
    tour = data.get("versionTour")
    if isinstance(tour, dict):
        for field in ("titleI18n", "contentI18n"):
            if tour.get(field) is None:
                continue
            errors.extend(check_object(path, f"versionTour.{field}", tour[field]))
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
                f"{path}: cannot check translations because the file is not valid "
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
