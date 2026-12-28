<img src="assets/tokentill.png" alt="TokenTill cash register" width="112" height="112">

# TokenTill

**Keep tabs on your AI spending.**

TokenTill reads local usage records, including SQLite databases and compressed logs, and estimates costs by provider and model. Reports work offline without API keys. Choose the desktop app for a dashboard you can open directly or the CLI for terminal reports, scripting and live monitoring.

![TokenTill desktop dashboard with sample data](dashboard.png)

## Install

### Homebrew

```sh
brew tap BrokeDevCoding/tap
brew install --cask tokentill-desktop   # desktop app (macOS)
brew install tokentill                  # command-line app (macOS and Linux)
```

Update with `brew upgrade`. If Homebrew asks you to trust the tap first, run `brew trust BrokeDevCoding/tap`. The packages come from this repository's releases, and the [tap](https://github.com/BrokeDevCoding/homebrew-tap) records their SHA-256 digests.

### Direct download

Download **TokenTill-Desktop** or **tokentill-cli** from [GitHub Releases](https://github.com/BrokeDevCoding/tokentill/releases/latest).

* **macOS 15 or newer:** Unzip the universal build and drag TokenTill.app into Applications. It contains Apple Silicon and Intel executables.
* **Windows x64 (experimental):** Extract the ZIP and double-click `TokenTill-Desktop.exe`.
* **Linux:** Install the `.deb` for your processor on Ubuntu 24.04 or compatible systems. Open TokenTill from Applications. The desktop renderer needs a Vulkan driver.

For the CLI, extract the whole archive. On Linux, leave `lib` next to `tokentill`. Run `./tokentill --help` or `.\tokentill.exe --help` in PowerShell. The Mac app is ad hoc signed and the Windows executable has no publisher signature. Your operating system may warn about downloads.

## Build on macOS

Install [Blood](https://github.com/anomalyco/blood) 0.0.24 and Xcode Command Line Tools. The build has been tested on Apple Silicon with Apple Clang 21. From the project directory:

```sh
blood pkg fetch
blood build -o ./tokentill
mkdir -p dist
blood build tokentill.gui.main -o ./dist/tokentill-gui
./tokentill
```

## Choose a view

```sh
./tokentill                         # today's table
./tokentill --fresh                 # check for new records now
./tokentill --weekly --json         # last 7 days, ready for a script
./tokentill --monthly --watch       # current calendar month in a live terminal
./tokentill --gui --refresh 5       # desktop window, refresh every 5 minutes
```

All views accept `--daily`, `--weekly` or `--monthly`. Live views scan immediately and every 15 minutes while open. Set `--refresh` to a whole number of minutes from 1 to 1440.

In `--watch`, press `D`, `W` or `M` to switch periods, `R` to refresh, `U` for updates and `Q` to quit. Scroll with the arrow keys or `j` and `k`. Use a terminal at least 42 columns wide and 12 lines tall.

## Updates

The desktop and terminal dashboards check GitHub in the background on launch and every 24 hours. Interactive CLI reports check after printing. The apps share a daily cache, including failed attempts. Checks request the latest stable release from GitHub without sending usage records. JSON and redirected reports skip checks. Set `TOKENTILL_NO_UPDATE_CHECK=1` to disable automatic checks.

The check uses the operating system's `curl` to request public release metadata over HTTPS. GitHub sees the network request, including your IP address. No GitHub login is needed. If `curl` is unavailable, reports still work and you can check the releases page in your browser.

* **Desktop:** Click **Check for updates**, then **Download** when a newer version appears. If the check fails, **Open releases** takes you to GitHub.
* **CLI:** Run `tokentill --version`, `tokentill --check-update` or `tokentill --update`. In the live view press `U` to check or download the version shown.

If you installed with Homebrew, run `brew upgrade` instead. Otherwise, downloads open in your browser. Quit TokenTill and replace the old app or CLI folder with the extracted copy. On Linux, install the new `.deb` over the old one. TokenTill never runs a downloaded executable automatically.

## Local data sources

| Client | Records read |
| --- | --- |
| OpenCode | `opencode*.db` under `~/.local/share/opencode`, including `session_message` and legacy `message` rows. Matching message IDs count once per database. |
| Claude Code | JSONL assistant usage in `~/.claude/projects` and `~/.claude/transcripts`, including subagents. Repeated message IDs count once. |
| OpenClaw | `openclaw-agent.sqlite` transcript events under `~/.openclaw/agents`, or `sessions/*.jsonl` for agents without that database. |
| Codex CLI | `token_count` events with `last_token_usage` in JSONL and Zstandard-compressed JSONL under `~/.codex/sessions` and `~/.codex/archived_sessions`. |
| Gemini CLI | `session-*.json` under `~/.gemini/tmp`. |

TokenTill follows `OPENCODE_DATA_DIR`, `XDG_DATA_HOME`, `CLAUDE_CONFIG_DIR`, `CODEX_HOME` and `GEMINI_CLI_HOME`. It uses local calendar dates. Coverage depends on which records the clients saved. Desktop chat histories, provider invoices and calls from other apps are outside these sources.

## Cache and refresh

The first scan can take a few seconds for large histories. The CLI prints progress on terminal stderr and keeps stdout clean for scripts. One-shot reports reuse a summary for up to 15 minutes. `--fresh` skips that summary. JSON includes `scanned_at` in UTC.

The live views show a cached report for the selected period while a background worker scans for changes. Switching periods cancels obsolete work. A new local day invalidates the previous day's summaries.

Cache files live under `~/.cache/tokentill` or `$XDG_CACHE_HOME/tokentill`. TokenTill caches usage from large or compressed transcripts by file identity, size and modification time, so even a fresh scan can skip unchanged files. It saves timestamps, provider and model names, costs, summary counts and hashed identifiers for deduplication. It doesn't save prompts or replies. You can delete the cache at any time.

## Reading the numbers

Costs are USD estimates. TokenTill uses the cost recorded by OpenCode and OpenClaw, including explicit zeroes. For token-only records it uses a built-in [rate table](pricing.blood), based on the [LiteLLM price catalog](https://github.com/BerriAI/litellm/blob/main/model_prices_and_context_window.json). Rates ship with the executable and can go stale. Actual bills can differ because of subscriptions, discounts or model variants.

The **Tokens** column counts every token a model processed or produced: input, output, cache reads and writes, and reasoning tokens where a client records them. Cache reads can make this much larger than the visible conversation. Each row and the report carry a `tokens` count in JSON. Rows from clients that don't record tokens add zero.

Rows without a known price show `Unpriced` (`priced: false` in JSON). Those messages count toward usage but add nothing to the estimate. `partial: true` warns of missing prices or skipped records. TokenTill sums unrounded costs before formatting each amount, so displayed rows can differ from the total by a cent.

## Submitting a pull request

**Sign every commit before opening a pull request.** GitHub must show **Verified** on each commit. Unsigned or unverified commits block merging, including commits from forks. A `Signed-off-by` line alone (`git commit -s`) does not create a cryptographic signature.

1. Fork this repository and create a topic branch from `main`.
2. [Set up commit signing on GitHub](https://docs.github.com/en/authentication/managing-commit-signature-verification) with SSH, GPG or S/MIME. Check that your commit email matches your signing setup. Use your GitHub no-reply address if you want to keep your email private.
3. Enable signing for this checkout with `git config --local commit.gpgsign true`. Run the tests below and commit with `git commit -S -m "Describe your change"`.
4. Push your branch and check **Verified** on GitHub before opening the PR. Explain what changed and how you tested it. Only include synthetic usage data in tests, screenshots and logs.

If your most recent commit is unsigned, run `git commit --amend --no-edit -S` on your own topic branch. If you already pushed it, coordinate with anyone sharing that branch before running `git push --force-with-lease`. The **Verified PR commits** check runs again after a push. Split PRs larger than 250 commits so GitHub can check the complete list.

## Development

See [AGENTS.md](AGENTS.md) for the code layout, safe test profiles, and checks for changes to readers, prices, caches and releases.

```sh
blood test
blood check
blood lint
```

The tests use sample data, a simulated clock and an offscreen desktop window. They don't read your usage history.

To release, set the same version in `package.blood` and `updates.blood`. If rates or the cache format changed, bump the cache revision in `cache.blood`. Run **Build TokenTill** on `main` in GitHub Actions. Leave **Publish** unchecked to test the packages. Enable it to create the version tag and release once all builds pass. Pushing a new matching `vX.Y.Z` tag also triggers publication. The release includes SHA-256 checksums.

## License

[MIT](LICENSE) © 2026 Eric Van Johnson

See [third-party notices](THIRD-PARTY-NOTICES.md) for credits and license terms.
