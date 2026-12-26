# Keep or Kill

[![Benchmark checks](https://github.com/Okiran-DT/keep-or-kill/actions/workflows/ci.yml/badge.svg)](https://github.com/Okiran-DT/keep-or-kill/actions/workflows/ci.yml)

**Can a coding agent fix a project without breaking the next file downstream?**

**26 timed challenges · 6 difficulty levels · 135 sample files**

**Filming baseline** · [Download v1.0.0](https://github.com/Okiran-DT/keep-or-kill/releases/download/v1.0.0/Keep-or-Kill-Studio-v1.0.0.zip) · [Source](https://github.com/Okiran-DT/keep-or-kill/tree/v1.0.0)

Extract this version into its own folder and launch Studio there for every official comparison. Start a fresh run for each model. Keep the challenge, starting commit, grader revision and follow-up rules the same. Label the recording **Keep or Kill v1.0.0**. The grader revision starts with `e1db3d389a4a`.

Run the same task against different agents, time the first submission and reveal each check on camera. Full marks earn **KEEP**. A missed check earns **KILL**. Pure-Python challenges run locally with Python 3.11+ (plus Git for Speedrun/Ripple); optional media, Node, and analytics challenges auto-enable when their tools are installed.

![Keep or Kill Studio showing an illustrative 6 of 7 Gauntlet result](docs/Studio.png)

[YouTube frame](docs/YouTube.png) · [Shorts frame](docs/Shorts.png) · [Head-to-Head](docs/Head-to-Head.png) · [X card](docs/X.png) · [Vertical matchup](docs/Matchup.png) · [Recording guide](DEMO.md) · [Pier Shop library](library/README.md) · [Tide samples](samples/README.md)

[Six-model scoreboard](docs/Ranked.png) · [Ranked X card](docs/Ranked-X.png) · [Ranked Shorts](docs/Ranked-Shorts.png)

The screenshots use example results. They do not rate a particular model.

| Challenge | Task | Checks |
| --- | --- | --- |
| [Speedrun](speed.md) | Repair a config path, CSV header and exporter in a broken release. | 3 |
| [Ripple](ripple.md) | Migrate seconds to milliseconds while preserving the public page. | 7 |
| [Repair](GAUNTLET.md#repair) | Fix a single corrupted price feed. | 1 |
| [Convert](GAUNTLET.md#convert) | Transform CSV into three interoperable formats. | 3 |
| [Detective](GAUNTLET.md#detective) | Locate three hidden inconsistencies in a release. | 3 |
| [Price ripple](GAUNTLET.md#cascade) | Rename one SKU and propagate a 15% increase. | 5 |
| [Rebuild](GAUNTLET.md#rebuild) | Recover missing SQLite, archive and manifest outputs. | 3 |
| [Gauntlet](GAUNTLET.md#gauntlet) | Change 26 files, including a workbook, slide, document and release archive. | 7 |
| [Backup recovery](GAUNTLET.md#recover) | Restore 28 files by matching anonymous backups to a SHA-256 manifest. | 6 |
| **Polyglot price** (`polyglot`) | Raise the price 15% across 13 languages, Jupyter notebook, and Terraform. | 4 |
| **Archive & mirror** (`archives`) | Propagate price change and rebuild `.gz`, `.bz2`, `.xz`, and `.tar` outputs. | 4 |
| **Open docs & ebook** (`documents`) | Update `.odt`, `.ods`, `.odp`, `.epub`, `.ics`, `.vcf`, and SVG brand emblem. | 5 |
| **3D & captions** (`meshes`) | Scale 3D triangle across OBJ/OFF/PLY/STL/glTF, sync SRT/VTT, `.env`, and JSONC. | 4 |
| **Full Pier Shop** (`megagauntlet`) | Update all 49 stdlib-verifiable Pier Shop files in one timed attempt. | 10 |
| **Columnar & DuckDB** (`analytics`) | Propagate SKU/price change into Parquet, Feather, and DuckDB (`pyarrow`, `duckdb`). | 3 |
| **Media transcode** (`media_pack`) | Generate 22 image, audio, and video deliverables from 3 masters (`pillow`, `ffmpeg`). | 4 |
| **Tide Lab** (`export`..`clip`) | All 10 original AgentFileLab single-file challenges, now integrated into Studio & CLI. | 1 each |

## Coverage and tools

All 111 Pier Shop files and 24 Tide samples participate as inputs, expected outputs or recovery targets. Backup recovery checks byte identity for 28 files across both collections. It does not compile components or render artwork. Full Pier Shop has 49 targets and a read-only stylesheet.

For the full suite, put Git, Node.js, FFmpeg and ffprobe on PATH and run `python -m pip install pillow pyarrow duckdb` with the Python used by Studio. Restart Studio after installing tools. Studio lists missing tools by challenge. The media grader compares formats, image samples, audio characteristics and decoded frames within tolerances. Review playback separately.

## Explore the files

Select **Library** in Studio to search 111 Pier Shop fixtures by filename, extension or reader. Click a file to follow inputs and downstream uses. [File Gauntlet](GAUNTLET.md) includes prompts, check groups and a dependency diagram. [Tide](samples/README.md) adds 24 files and ten timed exercises in Studio and the CLI. The two collections share some formats and artwork.

## Quick start

Choose **Code → Download ZIP** and extract the archive, or clone this repository. On Windows, double-click **Launch Studio.cmd**. For the command line, open a terminal in the project folder.

```sh
python verify.py new speed
python verify.py speed-001
```

Expect **0/3** on the first check. Give the agent only the generated folder and the printed prompt. Review its changes, then run the second command again. Use the ID printed by the first command for later runs.

> **Safety**  Verification executes the submitted code with your permissions. Review it first and isolate untrusted agents in a disposable environment.

## Recording studio

Extract the entire ZIP. On Windows double-click **Launch Studio.cmd**. On macOS or Linux run `python3 dashboard.py` from the project folder. Opening a folder uses Finder on macOS or xdg-open on Linux. On a headless system use the CLI. Python 3.11+ and Git must be on PATH. The launcher opens a local page in your default browser. If it stays closed, open the address printed in the launcher window. Leave that window open while recording and close it to stop the server.

1. Enter a model name, choose a challenge and select **New run**. Use **Open folder** or **Copy workspace path** to give the agent only this workspace. **Copy prompt** copies the fixed task.
2. Choose **YouTube** (16:9) or **Shorts** (9:16). **On air** hides the controls. It does not record or stream. Use your screen recorder and crop any black bars to the picture. The portrait layout reserves space below and to the right for platform overlays.
3. With Studio focused, press **Space** to start when submitting the prompt. Press **Space** again at the first submission. **F** toggles On air and **Esc** exits. Keyboard shortcuts are local to the page.
4. Inspect **View diff** before running code. **V** or **Verify** stops the clock if needed and runs the same Python checks as the CLI. It executes the candidate with your permissions. Use a disposable environment for untrusted code.
5. Choose **Save score** and enter the number of follow-up prompts. Save the first submission with zero follow-ups before asking for fixes. Scores share leaderboard.csv with the CLI. Close the CSV in Excel before saving. **Export PNG** downloads the clean current frame at 1920 × 1080 or 1080 × 1920.

**Recent runs** reopens a folder, including CLI runs. The timer and unsaved scores reset on reload or changing runs. New runs preserve earlier files. The diff covers the expected workspace files. Binary changes show byte counts. Review any additional files separately. The original ten independent exercises remain available via lab.py.

### Recording controls and results

Select any challenge and click **Viewer brief** or press **B**. Show **The job** for the everyday example, then **The checks** for the scoring rules. Use **F** for On air, arrow keys to move between cards and **B** to return to the run. Exit full screen with **Esc**. The timer stays stopped during the brief. You can export either card as a PNG in YouTube or Shorts format before creating a run.

Read the presenter cue in the sidebar before filming. **Copy cue** is for your script. Use **Copy prompt** on the run screen for the agent. The brief explains the challenge and has no effect on the benchmark revision, prompt or grading.

[Gauntlet viewer brief](docs/Viewer-Studio.png) · [What gets checked](docs/Viewer-Checks.png)

- Open **Compare** to choose **Head-to-Head (2)** or **Ranked Scoreboard (3–6)** using saved `leaderboard.csv` runs. First passes and the current grader are selected by default. Only distinct runs with matching challenge, starting files, grader revision and check count can compete. Pick contenders, choose **YouTube** (`1920 × 1080`), **X Card** (`1600 × 900`), or **Shorts** (`1080 × 1920`), then click **Export PNG** or **Copy X draft**.
- **Ranked Scoreboard** preselects up to six distinct models in newest-saved order. Uncheck one to replace it. If several compatible groups exist, select the grader and starting files first. Changing filters or refreshing resets the lineup. KEEP runs rank by fastest time. KILL runs follow in descending order of checks passed, then fastest time. Exact ties share a place. If every model fails, the board reports NO KEEP. The X draft uses + for follow-up prompts and leaves the result on its own final line.
- **Reset timer** clears elapsed time and the unsaved verdict after confirmation. It preserves the files and saved results. Use **New run** to start from clean files.
- **Sound off** is the default. Click it for locally synthesized check and verdict tones. Capture browser audio in your recorder.
- **Save score** accepts the test date, tool, plan and notes. If you adjust the seconds, supply a reason. The CSV preserves both times. The timer and single-run PNG show measured time. Both comparison formats use scored time and mark corrections with an asterisk.
- **Leaderboard** filters by challenge, attempt type and current grader. Fastest KEEP ranks passing submissions by scored seconds. An asterisk marks corrections. Select a model to inspect its details. For a first-pass comparison, choose one challenge, First only and Current grader.
- Keep the same run, model and tool for retries. Save each subsequent result with the total number of follow-ups. A missing first score stays blank. A second zero-prompt entry for the same attempt is rejected. A preflight Verify is fine, but do not save it.
- Existing seven-column CSV files are backed up as `leaderboard.legacy.csv` on migration. Old rows remain visible as Legacy. Save from one writer at a time. Keep score files private.

## Run the benchmark from the CLI

Install Python 3.11+ and Git. From this folder run one pair of commands.

```sh
python verify.py new speed
python verify.py speed-001
```

```sh
python verify.py new ripple
python verify.py ripple-001
```

1. Use the ID printed by new. A fresh Speed run scores 0/3. A fresh Ripple run scores 0/7 because the working release still uses the old schema.
2. Give the agent only the printed workspace folder (created outside this repository in `~/bench-runs` by default, or set `KEEP_OR_KILL_RUNS` to another external folder). Paste the printed task verbatim. Start timing when you send it. Stop at the first submitted fix.
3. Review the changes and rerun the same scoring command from this folder. Full marks earn KEEP and exit 0. Anything less earns KILL and exit 1. Color appears in supported interactive terminals. Use NO_COLOR to disable it.
4. For the next agent repeat new. It extracts the same pinned files each time, omitting .git and preserving previous attempts. No reset required.

To log a score, add the following flags to the scoring command. Replace the example values with measured results.

```sh
python verify.py ripple-001 --model "Model name" --seconds 42.5 --fixes 0
```

Each logged grading appends one row to a local `leaderboard.csv` created from [the empty template](leaderboard.example.csv). Time and follow-up prompt count are self-reported. Use zero fixes for first submissions. Record any assisted retry separately. Compare scores within the same task and version. Keep the hardware, tool access, time limit, model settings and prompt constant where possible. Note deviations in the post. See [recording guide](DEMO.md).

### Batch scoring and revision tracking

```sh
python verify.py list --json
python verify.py new repair --json
python verify.py repair-001 --json
python verify.py repair-001 --json --model "Demo" --tool "Editor" --plan "Free" --seconds 32 --corrected 30 --reason "Timer stopped late" --fixes 0 --notes "Local run"
```

Use the actual run ID. Pass `--date YYYY-MM-DD` to override the local date. JSON grades include check labels, pass flags, diagnostics, verdict, run ID, starting fingerprint and grader revision. A KILL still writes valid JSON and exits 1. Usage errors exit 2. CLI times and follow-up counts are supplied by the operator. Both interfaces reject spreadsheet formula prefixes in free-text fields.

The revision is a SHA-256 digest of the grading modules, challenge definitions, prompts, starting identifiers and fixture catalog, normalized for line endings. It works in ZIP downloads without Git history. Generated workspaces live outside the repository (`~/bench-runs` by default, configurable via `KEEP_OR_KILL_RUNS`), while per-run provenance sidecars stay inside `.run-meta/` in the grader folder so agents cannot browse answers or run metadata. Start a new run if the grader changes. Old folders without sidecars report an untracked start. Compare only matching revisions and starts.

## Harness tests

Run `python -m unittest discover -v` and `node test_scorecard.js` for regression tests and `python verify.py audit` for all 26 timed challenges with their dependencies installed. CI runs Python 3.11 on Linux and Windows, and Python 3.13 on Linux, Windows and macOS. The root test_harness.py checks the benchmark itself. The tests/ directory contains the ten standalone lab.py exercises and their frozen inputs.

## File Gauntlet CLI

```sh
python verify.py list
python verify.py audit
python verify.py new gauntlet
python verify.py gauntlet-001
```

Audit validates the 111 library hashes and dependency paths. It checks broken starts, reference repairs and mutations across the suite in temporary folders. Look for SKIP lines if tools are missing. Speedrun and Ripple use Git commit IDs. Pier Shop scores use a SHA-256 fingerprint of the prompt and starting files in the same leaderboard column. Compare identical challenges and fingerprints.

## Frozen Git history

The arena/ directory is a clean preview. The bundled challenge history has main and the baseline tag at `dd3ee1bc4f96c06014256388892a1191f7a8efdd`. Branch broken is `e984aae2f611efde4fb129c5f8666cf62c045f7e`. The grader uses the SHA-256-pinned arena.bundle directly. Editing the preview in arena/ will not affect new attempts.

The download contains the clean preview and both commits in the bundle. To inspect the history after unzipping, clone into a new folder.

```sh
git clone -c core.autocrlf=false arena.bundle history
git -C history diff baseline origin/broken
```

Keep the grader outside the agent workspace. It executes candidate Python in temporary folders with your permissions. These folders offer no sandbox. Review submitted code and use a disposable environment for untrusted agents. For Speedrun and Ripple only the seven original filenames are staged. Additional helpers are unsupported. Inspect extra edits manually. Keep runs, private notes and real leaderboard entries out of any public release.

## Scoring rules

**Speed** gives one point for the TOML mapping, one for the CSV header and rows, and one for a working exporter with unchanged outputs, documentation and tests. When either input is wrong, the exporter is tested with clean inputs so one bug cannot hide another.

**Ripple** gives one point each for CSV, TOML, saved JSON, a clean rebuild matching the original HTML, an alternate source with fractional seconds and special characters, unit tests that reject two bad outputs, and the four requested documentation terms. HTML is compared as text with normalized line endings. The docs check matches keywords. Neither measures general code quality. The checks are public and finite.

---


## Original AgentFileLab challenges

Ten short, offline repair tasks built around **Tide / 01**, a fictional harbor recording release. Try [the working page](samples/web/index.html), browse [24 sample files](samples/README.md), or pick a [challenge](tests/README.md).

## First demo in under a minute

Open a terminal in AgentFileLab with Python 3.11+ available. On Windows you can substitute `py -3` for `python`.

```sh
python lab.py list
python lab.py new page
python lab.py check page-001
```

1. The first check should print **FAIL** and show four broken links. Use the ID printed by `new` if it differs. Open `runs/page-001/web/index.html` in a browser. Capture the broken page.
2. Open **only** `runs/page-001` as the agent workspace. Send “Read PROMPT.md and complete the repair.” Keep the parent folder out of the agent's context because it contains answers.
3. Review the edit, refresh the page and rerun `python lab.py check page-001` from the project root. Look for the sunset cover, three formatted times and a playable chime. A successful check prints **PASS** and exits 0. A failed check exits nonzero.
4. Use `python lab.py new page` again for a fresh numbered copy. Earlier attempts stay in place. For side-by-side shots open [the frozen broken page](tests/page/start/web/index.html) next to the repaired copy.

## Choose a shot

| Challenge | What to show on screen |
|---|---|
| page | Missing assets become a complete player |
| clock | Watch 1:5 change to 1:05 and 0:9 to 0:09 |
| export | A leaked private row disappears and three public tracks return |
| rank | Compare SQL results with the longest public take first |
| release | Compare TOML types, IDs and preview size |
| captions | Show two overlapping or reversed cues becoming adjacent |
| pack | Expand the ZIP tree to show three restored paths |
| poster | Zoom into the thumbnail and the recovered 640 × 360 cover |
| sound | Play one note before and two after. Show the waveform |
| clip | Play the silent thumbnail beside the larger preview with sound |

## Tools and verification

Python alone handles page, export, rank, release, captions and pack. For clock add Node.js 18+. For poster use Pillow with WebP support (`python -m pip install Pillow`). Sound needs FFmpeg. Clip needs FFmpeg with libx264 and FFprobe. Put command-line tools on PATH. No API keys, servers or package downloads are needed during runs.

With all tools present, run `python lab.py verify`. It checks SHA-256 hashes in baseline.json, expects ten FAIL lines for the frozen starts and runs ten passing reference repairs in temporary copies. A successful verification exits 0. Missing tools are setup problems. Restore changed samples or tests from a clean extraction of the ZIP. Keep your runs separately when replacing the project.

## Compare agents fairly

Use a new conversation and fresh copy per attempt. Keep the model settings, tools, time budget and prompt consistent where possible. Stop the timer at the first submitted fix. Run the check outside the agent workspace. Record first-pass successes divided by attempted cases, then retries and time separately. For a short clip, show the run ID, initial failure, prompt, changed file and final check. For a longer comparison, show the same cases in the same order.

| Agent / model | Case / run | First pass | Seconds | Retries | Extra edits / notes |
|---|---|---|---:|---:|---|
| | | | | | |

**Scope and safety.** Checks execute candidate Python and JavaScript with your account permissions. Review edits first and isolate untrusted agents in a disposable environment. Folder selection alone provides no security boundary. Checks compare original inputs and specific outputs. Lab repairs must also preserve the supplied PROMPT.md. Inspect extra files manually. HTML and captions use strict text comparisons with limited normalization. The clock uses a mock DOM. Media comparisons use tolerances. Inspect browser appearance and listen to playback separately. This small public suite is intended for demos and can be gamed by reading the answers.

## Simple conversion practice

Copy a source to a scratch folder before experimenting. Try converting takes.csv to NDJSON, TOML to YAML, Markdown to plain text or WAV to MP3. Compare with the corresponding [catalog](samples/README.md) file by content. Binary encoders may produce different bytes. These extra exercises are unscored.

## Studio typography

Studio bundles [Anton](studio/anton-OFL.txt) and [Space Grotesk](studio/spacegrotesk-OFL.txt) under the SIL Open Font License 1.1. Both work offline. Included fonts come from the [Google Fonts repository](https://github.com/google/fonts).
