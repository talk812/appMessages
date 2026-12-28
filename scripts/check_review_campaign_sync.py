#!/usr/bin/env python3
"""Fail when the iOS and Android catalogs disagree on reviewCampaignV2."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

FILES = ("AppMessages.json", "AndroidAppMessages.json")
FIELD = "reviewCampaignV2"


def check(root: Path, rev: str | None) -> list[str]:
    campaigns = []
    for path in FILES:
        try:
            if rev is None:
                text = (root / path).read_text(encoding="utf-8")
            else:
                text = subprocess.check_output(
                    ["git", "show", "--end-of-options", f"{rev}:{path}"],
                    cwd=root, encoding="utf-8",
                )
            data = json.loads(text)
        except subprocess.CalledProcessError:
            return [f"Cannot read {path} at {rev}."]
        except (OSError, ValueError) as err:
            return [f"{path}: cannot read catalog JSON ({err})."]
        if not isinstance(data, dict):
            return [f"{path}: catalog must be a JSON object."]
        campaign = data.get(FIELD)
        if campaign is not None and not isinstance(campaign, dict):
            return [f"{path}: {FIELD} must be an object or null."]
        campaigns.append(campaign)

    ios, android = campaigns
    if ios is None and android is None:
        return []
    if ios is None or android is None:
        missing = FILES[0] if ios is None else FILES[1]
        return [f"{missing}: missing {FIELD}. Update both catalogs in the same PR."]

    # Sorted JSON ignores object key order and distinguishes true from 1.
    different = [
        key for key in sorted(ios.keys() | android.keys())
        if key not in ios or key not in android
        or json.dumps(ios[key], sort_keys=True) != json.dumps(android[key], sort_keys=True)
    ]
    if different:
        return [
            f"{FIELD} differs between {FILES[0]} and {FILES[1]} "
            f"({', '.join(different)}). Update both catalogs in the same PR."
        ]
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--commit", "--rev", help="Git revision to read. Defaults to the working tree."
    )
    args = parser.parse_args()
    errors = check(Path(__file__).resolve().parents[1], args.commit)
    if errors:
        print("\n".join(errors))
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
