# Recording guide

Start with one question in your own voice. In Studio, choose the challenge, open **Viewer brief** and read the presenter cue. Press **F** to show just the graphic. Use **→** to reveal the checks and **B** to return to the run. The clock only starts when you start it. The cards also work before creating a workspace. For Shorts, export the opening card and cut directly to the agent.

## 35-second speedrun

| Time | Picture | Voice |
|---|---|---|
| 0–4 s | Show the red 0/3 summary. | “Three bugs. One prompt. Can it fix the whole release?” |
| 4–9 s | Show the model, run ID, commit and stopwatch. | “Every agent gets the same seven files.” |
| 9–22 s | Cut between the config, CSV header and exporter edits. | “The wrong filename masks the bad header. Fix those and the exporter still crashes.” |
| 22–30 s | Rerun the grader. Leave all three lines visible. | Read the actual score and elapsed time. |
| 30–35 s | Show the verdict and leaderboard row. | State how many follow-ups you used. |

Start in the project root. Crop the shell prompt and account name. If you speed up footage, keep actual elapsed time visible. The saved page can look correct while the build fails. Show the rebuild check.

## Ripple dependency map

```text
release.toml ── source path and field ─┐
                                      ├── build.py ──┬── playlist.json ── test_release.py
takes.csv ───── IDs, times, visibility ┘              └── index.html

README.md explains the units used across the release.
```

## X post template

I gave [model] one change across six file types. Convert seconds to milliseconds and keep the page looking exactly the same.

The trap is 59,999 ms. Round up and the listener sees 1:00 a second early. Our normal preview never shows the bug.

[score]/7 · [time]s · [fixes] follow-ups · [verdict]
Keep or Kill · Ripple · dd3ee1b

## Longer explainer

Show Jetty, East at 1:05. Put the old value 65 beside the new 65000. Show the same page after migration, then switch to the alternate input at 59,999 ms. A correct player shows 0:59. Close on the grader and name the failed checks. Use actual model output, or label a deliberately seeded failure as a demonstration.

## File Gauntlet episode

Open Library and search for products.csv. Follow the inputs into the workbook, then cut to the live challenge. Start with the question “If the shelf price changes, how many files does an agent forget?” Time the same prompt on every model. After grading, open Details & diff. Show the old and new prices in the spreadsheet and compare them with the JSON inside the ZIP. End on the seven-group verdict. Label reference repairs as demonstrations.
