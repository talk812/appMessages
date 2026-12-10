#!/usr/bin/env python3
"""Fail when catalog content changes without a higher version."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

FILES = ("AppMessages.json", "AndroidAppMessages.json")
IGNORED = ("version", "updatedAt")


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


def payload(data: dict) -> dict:
    return {key: value for key, value in data.items() if key not in IGNORED}


def describe_bump(path: str, new_version, old_version) -> str:
    if type(new_version) is not int:
        return (
            f"{path}: version must be a JSON integer so installed apps can refetch "
            f"(found {new_version!r})."
        )
    if type(old_version) is int and new_version == old_version:
        return (
            f"{path}: catalog content changed but version is still {new_version}, "
            "the same as the base. Increment version so installed apps refetch."
        )
    if type(old_version) is int and new_version < old_version:
        return (
            f"{path}: catalog content changed but version went from {old_version} "
            f"to {new_version}. Increment version past {old_version} so installed "
            f"apps refetch. A lower version does not refresh clients that already "
            f"stored {old_version}."
        )
    return (
        f"{path}: catalog content changed but the base version is {old_version!r}. "
        "Set version to an integer greater than the last published catalog."
    )


def check_file(path: str, new_text: str | None, old_text: str | None) -> list[str]:
    if new_text is None:
        return []
    try:
        new_data = json.loads(new_text)
    except json.JSONDecodeError as err:
        return [
            f"{path}: cannot check the catalog version because the file is not "
            f"valid JSON ({err.msg} at line {err.lineno}). Fix the JSON syntax first."
        ]
    if not isinstance(new_data, dict):
        return [f"{path}: catalog must be a JSON object."]
    if old_text is None:
        version = new_data.get("version")
        if type(version) is not int or version < 1:
            return [
                f"{path}: version must be a positive JSON integer (found {version!r})."
            ]
        return []
    try:
        old_data = json.loads(old_text)
    except json.JSONDecodeError as err:
        return [
            f"{path}: cannot check the catalog version because the base file is not "
            f"valid JSON ({err.msg} at line {err.lineno}). Fix the JSON syntax first."
        ]
    if not isinstance(old_data, dict):
        return [f"{path}: base catalog must be a JSON object."]
    if payload(new_data) == payload(old_data):
        return []
    new_version = new_data.get("version")
    old_version = old_data.get("version")
    if type(new_version) is int and type(old_version) is int and new_version > old_version:
        return []
    return [describe_bump(path, new_version, old_version)]


def check(root: Path, rev: str | None, base: str) -> list[str]:
    errors = []
    for path in FILES:
        errors.extend(
            check_file(
                path,
                load_text(root, rev, path),
                load_text(root, base, path),
            )
        )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, help="Git revision to compare against.")
    parser.add_argument(
        "--rev",
        help="Git revision to check. Defaults to the working tree.",
    )
    args = parser.parse_args()
    errors = check(repo_root(), args.rev, args.base)
    if errors:
        print("\n".join(errors))
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
