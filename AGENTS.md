# Working on TokenTill

TokenTill estimates AI usage costs from records on the user's machine. All three views use one scanner and one report format. Keep reporting usable offline, even when update checks fail.

## Build and verify

Use the [Blood](https://github.com/anomalyco/blood) version pinned in `package.blood` (currently 0.0.24). Commit `package.lock` with intentional dependency changes. The native UI also needs a platform toolchain. See `.github/workflows/release.yml` for exact Linux packages, the renderer version, and Windows SDK setup. On Apple Silicon use Xcode Command Line Tools.

Run these commands **sequentially** from the repository root. Blood syncs disk edits to its store automatically. Concurrent compiler invocations in one checkout can supersede each other.

```sh
blood pkg fetch
blood test
blood test --engine native
blood check
blood lint
mkdir -p dist
blood build tokentill.main -o dist/tokentill
blood build tokentill.gui.main -o dist/tokentill-gui
```

For a short edit cycle, run `blood test scan_tests.blood` or the relevant test file. Always run `blood check` and `blood test` after edits. Build both entry points before shipping: tests can miss errors in code used only by `main`.

Use `blood guide`, `blood guide std`, and `blood guide list` for syntax, standard library signatures and available topics. Look up an exact API with `blood show --docs std.sys.Fs.read_at` or `blood map --sig 'ui.app.Runner.*'`. Keep `std.sys.Host` at program and test roots. Declare the services each helper needs explicitly.

## Test without reading someone's usage

Use generated fixtures, `std.sys.MemFs`, `std.sys.Clock.Test`, `std.sys.Process.Test` and the headless UI runner. For a Unix CLI smoke test, start with an empty environment and a temporary home:

```sh
profile=$(mktemp -d)
env -i HOME="$profile" TOKENTILL_NO_UPDATE_CHECK=1 ./dist/tokentill --fresh --json
env -i HOME="$profile" TOKENTILL_NO_UPDATE_CHECK=1 ./dist/tokentill --watch
```

Expect zero messages until you add synthetic files. Press `Q` to quit. Remove the temporary profile when finished. On Windows see `profile()` in `release/package.py` for the `USERPROFILE` fallback and directory overrides. Changing only `HOME` can still read real data if a client override is set.

Never commit usage databases, transcripts, tokens, real report output, cache files, environment files or personal paths. Use the `sample()` fixture in `live_tests.blood` for screenshots. Check staged files, Git author and committer email, and archive contents before publishing. Use a GitHub no-reply address for public commits.

## Pull requests

Sign each commit (`git commit -S`) and confirm GitHub marks it **Verified** before opening a PR. Follow [Submitting a pull request](README.md#submitting-a-pull-request). If signing is unavailable, tell the contributor what failed. Never turn signing off to get past a failed commit. The signature workflow uses `pull_request` with a read-only token and GitHub metadata only. Never check out a PR branch or execute contributor code there. `pull_request_target` fails at startup in this organization.

## Where to change behavior

| Files | Responsibilities |
| --- | --- |
| `main.blood`, `gui.blood` | CLI flags, JSON, progress, separate desktop entry point, task and channel lifetime. |
| `scan.blood` | Source discovery, file identity and modification checks, cached events, deduplication and cancellation. |
| `databases.blood` | Read-only SQLite queries. OpenCode's current and legacy tables can contain the same message IDs. Prefer the newer rows. |
| `transcripts.blood` | JSONL chunk boundaries, streaming Zstandard, session context and per-client token fields. |
| `pricing.blood`, `report.blood` | USD per million tokens, aggregation and missing-price handling. Round only for display. |
| `cache.blood` | Environment overrides, local calendar ranges, profile isolation and atomic snapshots. |
| `live.blood`, `desktop.blood`, `terminal.blood`, `table.blood` | Shared dashboard state, desktop controls, keyboard handling and terminal layout. |
| `updates.blood` | Daily release lookup, stable version comparison and browser download URLs. |
| `assets/` | Source logo and desktop icons. See [regeneration instructions](assets/README.md) before changing the artwork. |
| `release/package.py`, `.github/workflows/release.yml` | Native builds, license notices, package tests, checksums and publication. Python is used for packaging only. |

## Change checklist

* **Readers:** add the client to discovery and parse only usage metadata. Keep SQLite read-only and stream large logs. Test a repeated event, an incomplete record and an event outside the period. Do not cache conversation text or raw message IDs.
* **Costs:** a recorded zero is a valid price. Unknown prices still count toward messages and mark the report partial. Avoid charging cache reads twice. Add a numeric fixture and bump the cache revision in `cache.blood` when rates or cached meanings change. File caches store calculated costs.
* **Dates:** local midnight is inclusive and the next midnight exclusive. The weekly view includes today and six previous days. Resolve both midnights independently for daylight saving changes.
* **Live views:** keep scans and network requests off the UI thread. Ignore replies for superseded periods. Test quitting, refreshing and switching periods during a scan. Keep progress and notifications out of JSON and redirected reports.
* **Updates:** keep the endpoint fixed to the public repository. Accept only validated stable tags. Match download names to `release/package.py`. Never send usage data or run downloaded binaries. Exercise the timeout, failed lookup, opt-out and a cached newer version without relying on a live release.
* **Releases:** keep `package.blood` and `updates.blood` versions equal. Run the workflow without publication first. Inspect all eight packages and the checksums. Publishing creates a tag and a release; do so only when explicitly requested. Never replace an existing release to fix a version mismatch.
