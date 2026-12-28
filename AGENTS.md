# AGENTS.md

Guardrails for the next agent (Cursor, Claude, Grok Bot, or anyone else) editing this repo.

## What this repo is

In-app announcements and `versionTour` for the Kwhit app.

- `AppMessages.json` — iOS catalog. Its `version` integer is independent of Android.
- `AndroidAppMessages.json` — Android catalog. Its `version` integer is independent of iOS.
- `AndroidBetaTesters.json` — Android beta tester ids. Only the JSON syntax check covers it.
- `images/` — files the catalogs link to.

Usually edited by the「App 訊息管理」Grok Bot.

Installed apps refetch a catalog when its integer `version` increases. `updatedAt` is not that signal.

## How to land a change

Decided 2026-12-10. Do not push to `main`.

1. Branch from `main`.
2. Before opening the pull request, if `reviewCampaignV2` changed in either catalog, run `python3 scripts/check_review_campaign_sync.py` and require exit 0. No workflow runs this check yet.
3. Open a pull request into `main`.
4. Wait until every GitHub Actions check on that pull request is green. For campaign changes, also confirm the manual `python3 scripts/check_review_campaign_sync.py` result is attached, because green checks do not cover it.
5. Merge only after Cheng Wei confirms.

All five workflows trigger on `pull_request` only. A direct push to `main` skips them.

## Checks

The five workflows added in pull requests #6–#10 each run one script, then the matching proof under `tests/`. Run the review campaign check locally before opening a PR. It has no workflow yet. Wiring it into a pull request workflow is an open follow-up: the gardening push token lacks `workflow` scope, so `.github/workflows/` cannot be changed here. Until then this check is manual only, and M2 is not automatically guarded.

If a check fails, fix the catalog content. Do not edit `scripts/`, `tests/`, or `.github/workflows/` to make a failing catalog pass, and do not skip the check. If you think the check is wrong, stop and tell Cheng Wei.

### Valid JSON

- **What.** `scripts/check_json.py` parses `AppMessages.json`, `AndroidAppMessages.json`, and `AndroidBetaTesters.json`. Strict JSON only: double-quoted strings, no trailing commas, no comments.
- **Why.** Five commits on history do not parse. Four end with a trailing comma (`2e87e0c`, `3db156e`, `ee7bc0d`, `fb9e23c`). One has an unquoted URL (`c766503`). A client cannot load a catalog that does not parse.
- **Check.** Workflow **Catalog JSON** (pull request #6), `.github/workflows/check-json.yml`.
- **Fix.** Remove the comma after the previous value, or wrap the URL in double quotes. Then `python3 scripts/check_json.py`.

### Catalog version

- **What.** `scripts/check_catalog_version.py --base <pull request base sha>` diffs each catalog against the base and ignores `version` and `updatedAt`. If anything else changed, `version` must be a JSON integer strictly greater than the base. The same number fails. A lower number fails. Bump only the file you changed. `AndroidBetaTesters.json` is not in this check. A commit that changes only `version` or `updatedAt` passes.
- **Why.** Apps refetch from that integer. When this check was added, 26 first-parent commits had changed catalog content and left `version` the same, so clients that already stored that number would not refetch. Example: `3ebfd0c` added message `20260915-1.8.7` and stayed on 22; `785e92e` bumped it to 23 and changed nothing else. `4ce0ffc` moved the iOS catalog from 36 back to 35. A lower number does not refresh clients that already stored 36.
- **Check.** Workflow **Catalog version** (pull request #7), `.github/workflows/check-catalog-version.yml`. It passes the pull request base SHA.
- **Fix.** Set `version` to an integer greater than the base. To undo a message or a tour, put the previous text back and still increase `version`. Do not decrease it. Locally, after `git fetch origin main`: `python3 scripts/check_catalog_version.py --base origin/main`.

### zh, en, and ja

- **What.** `scripts/check_i18n.py` checks every `titleI18n`, `bodyI18n`, `versionTour.titleI18n`, and `versionTour.contentI18n` that is present. The object must contain exactly `zh`, `en`, and `ja`, each a non-empty string. Extra keys fail. A message that omits the translation object is left alone.
- **Why.** `20261201-community-summary` was published with `en` and `ja` only (`4fad561` on iOS, copied to Android in `b2f0eb8`). `zh` was added later (`df63ced`, `b99a243`).
- **Check.** Workflow **Catalog translations** (pull request #8), `.github/workflows/check-i18n.yml`.
- **Fix.** Add the missing language, or remove the extra key. Do not invent a translation object for a message that has none (see below). Then `python3 scripts/check_i18n.py`.

### versionTour title matches latestVersion

- **What.** `scripts/check_version_tour_title.py` finds dotted version numbers (`1.3`, `1.3.1`) in `versionTour.title` and in each `titleI18n` string. Any number that is not exactly `latestVersion` fails. A title with no version number is allowed.
- **Why.** Android `latestVersion` `1.3.1` was titled `Kwhit 1.3 更新` (`7fd4f68`), so the patch number was dropped. `fe523f0` (`1.3.2`) wrote the full version again.
- **Check.** Workflow **Version tour title** (pull request #9), `.github/workflows/check-version-tour-title.yml`.
- **Fix.** Put the full `latestVersion` string in `title` and in every `titleI18n` value that mentions a version. Then `python3 scripts/check_version_tour_title.py`.

### imageURL is not an SVG

- **What.** `scripts/check_image_url.py` fails when a message `imageURL` ends in `.svg` (case-insensitive; a query or fragment is ignored).
- **Why.** The app cannot render SVG. Message `20260915-1.8.7` pointed at `images/kwhit1.8.7.svg` (`3ebfd0c`). `4fc9657` switched that field to the PNG. `images/kwhit1.8.7.svg` is still in the repo so an older raw URL keeps resolving. The current catalog points at the PNG. Do not delete the SVG to clean the tree.
- **Check.** Workflow **Inbox image URL** (pull request #10), `.github/workflows/check-image-url.yml`.
- **Fix.** Point `imageURL` at a PNG or JPG. Then `python3 scripts/check_image_url.py`.

### reviewCampaignV2 matches across platforms

- **What.** Compare only `reviewCampaignV2` in `AppMessages.json` and `AndroidAppMessages.json`, including nested content and array order. Object key order is ignored. A missing or null campaign means the campaign is off. Both platforms must agree. Messages, `versionTour`, and catalog versions remain independent.
- **Why.** PR #32 (`c588cd23`) changed only the iOS campaign. The platforms showed different `prompt` and `threadsShare` copy until PR #33 (`7edc55cc`) updated Android.
- **Publish.** Add, change, or remove the campaign in both files in the same PR. Increase each catalog's integer `version` above its own base version. Run `python3 scripts/check_review_campaign_sync.py` and `python3 scripts/check_catalog_version.py --base origin/main`.
- **Prove.** Run `python3 tests/test_check_review_campaign_sync.py` with both commits available locally. To replay individually, `python3 scripts/check_review_campaign_sync.py --commit c588cd23` must exit 1 and name both differing fields. Run the same command with `--commit 7edc55cc` and expect `ok` (exit 0).

## Copy left as-is

Do not change these, and do not add translations, unless Cheng Wei asks.

- `20261127-brand-label` has `title` and `body` only, on both platforms. No `titleI18n` or `bodyI18n`. The translation check allows that. Filling it in would be new copy.
- `20260922-share-import` differs on purpose. iOS says to tap Share and pick Kwhit. Android says to use the system share sheet. `body` and `bodyI18n` (`zh`, `en`, `ja`) all differ. The titles match.
- `welcome-ig-v2`: iOS sets `imageName` to `AppMessageWelcomeIG`. Android leaves `imageName` null. Both catalogs use the same remote `imageURL`.

## Related repos

These exist under `talk812`. This file does not govern them.

- `ChargingWallet` — the Kwhit app
- `chargeOperators`
- `kwhit-website`

Maintained by samwise. When a check is added or its rule changes, update this file in the same pull request.
