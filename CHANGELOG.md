# Changelog

<!-- insertion marker -->
## [Unreleased]

- Desktop uses the same dataset as the browser: lines, Histogram, Live Monitor and statistics all read one ordered sequence of your files. Two runs that both restart at 0 ps now plot one after the other on a **Sample** axis, and Cumulative and Running Average no longer double back.
- Desktop Histogram draws one KDE of all shown files instead of one per file.
- Browser: **Show files separately** now colors each file's part of that same sequence, so the lines line up with the averages.
- Box files are always read by PQAnalysis; a wrong column count now names the bad line (#118).
- `PQEnalyzer.web.serve()` now refuses non-loopback hosts, like `pqenalyzer web`; the browser view has no login, so it only listens on 127.0.0.1, localhost or ::1 (#117).

## [v0.16.0] - 2026-12-15

- Browser: dark mode. The view follows your system setting, and the header button picks System, Light or Dark; charts switch to dark colors too. The theme is a calm blue-gray shared by all PQ apps.
- Browser: Series and Histogram are a compact switch next to the chart, so the chart gets one more row. Auto-refresh is a labeled **Auto** toggle in the header.
- Browser: the whole view uses one background tone, so the main area no longer looks like a separate window.
- Browser: on phones with several files, the Series/Histogram switch stays whole; the Files button gets its own line.
- Browser: files without parameter names show one clear hint about the .info file instead of an empty grid.

## [v0.15.0] - 2026-12-15

### Faster browser view

Checked on a simulated mobile link and with a 200,000-row run.

- `pqenalyzer web` loads much faster over slow links: responses are compressed (about 3× less data) and the browser keeps the app's files between visits.
- A live update needs 4 requests instead of 9 (about 1.6 → 0.9 s at 300 ms per round trip), and the chart stays on screen and keeps your zoom.
- Refreshing a long run reads only the new rows and skips unused statistics (200,000 rows: 0.76 → 0.06 s per update). A half-written last line no longer breaks the refresh.
- Charts with a mean or average open one round trip sooner, and requests after a pause no longer wait an extra round trip.

### Files

- The tooltip names the file of each point, a **Files** list hides single files, and **Show files separately** draws one line per file.

## [v0.14.0] - 2026-12-09

### Many files and long runs

Checked with 60 files and with one 500,000-row run.

- **Join files** draws restart files as one line in time order. It starts checked for more than eight files that follow each other, and your last choice is remembered.
- Click a line to highlight it and see its file name and value.
- **Files: 60 shown** opens a list to hide or show single files in every plot. Hidden files are remembered.
- Long runs are much faster: Histogram opens in milliseconds, plots draw only the points you can see, and Auto-Refresh reads only new rows (refresh 19 s -> 1.5 s for 500,000 rows).
- Zoom and pan stay while Auto-Refresh adds data. Home returns to the full, growing view.
- Hide or show the legend in Plot and Live Monitor. Large legends start hidden.
- Statistics and the browser join separate time segments in time order, so `run-*.en` keeps `run-2.en` before `run-10.en`.

### Live runs

- Every changed file refreshes, not just the last one. A broken line in one file no longer stops the others, and the status names that file.
- Empty files from a job that has just started open as "waiting for data".
- Auto-Refresh no longer stops silently when the file watcher logs an error.

### Clearer Desktop

- The controls name the plot they edit, and a plot says why an overlay is missing.
- A running-average window longer than the data uses all samples.
- **Plot text size** and **Window length (samples)** say what they change.
- Startup errors name the file that cannot be read.
- The main window and the file list work with the keyboard: Tab, Space or Enter, and Up or Down.
- Ticks and menu arrows show correctly on Linux Pythons whose Tk cannot load CustomTkinter's icon font (they showed "Z" and "Y").

### Fixes

- Closing a plot window frees its memory (about 15 MB per window with 60 files).
- Histogram keeps narrow peaks visible next to a few extreme values.

## [v0.13.0] - 2026-12-04

- Use `--remote` at web startup for a private link or SSH instructions.
- Live charts catch up automatically when PQ finishes writing an incomplete energy row.

## [v0.12.0] - 2026-12-01

- Open live run output from PQSetup and show simulation steps and remaining time.
- Show compact status check symbols with optional details.

## [v0.11.0](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.11.0) - 2026-11-23

### Added

- Use the shared app header, Help and health checks. Move chart mode and auto-refresh beside the charts.

### Changes

- Open PQ energy files that start with the `# PQ energy file` header
  without a `.info` file; column names and units come from the header (#122).
- Tests cover the `step` time unit PQAnalysis 1.9 gives PQ files without a timestep (#124).

## [v0.10.2](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.10.2) - 2026-10-06

[Compare with v0.10.1](https://github.com/MolarVerse/PQEnalyzer/compare/v0.10.1...v0.10.2)

### Changes

- Give terminal help plus desktop and browser startup the shared PQ wordmark
  and layout.
- Report desktop and server readiness, input changes, successful refreshes,
  refresh errors and clean shutdowns without routine HTTP noise.
- Add `--log-level` controls; debug mode includes Uvicorn and HTTP access
  diagnostics.

## [v0.10.1](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.10.1) - 2026-10-06

[Compare with v0.10.0](https://github.com/MolarVerse/PQEnalyzer/compare/v0.10.0...v0.10.1)

### Changes

- Show a compact server startup summary using the shared PQ accent.
- Announce the URL and open the browser after successful server startup.
- Keep routine server logs quiet and stop without a traceback on Ctrl+C.
- Respect NO_COLOR, plain terminals and redirected output.
- Add visual desktop and browser guides, explain the Tkinter default, and
  document server startup and SSH/VPN access.

## [v0.10.0](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.10.0) - 2026-10-02

[Compare with v0.9.2](https://github.com/MolarVerse/PQEnalyzer/compare/v0.9.2...v0.10.0)

### Upgrade

- The TUI command is removed. Use `pqenalyzer web --no-open FILE` and SSH
  forwarding for remote analysis. Bare `pqenalyzer FILE` still opens the GUI.

### Changes

- Document direct and jump-host SSH access; print the browser URL on startup.
- Use six dashboard columns on ultrawide desktops.
- Correct the cumulative-average key and migrate saved browser settings.
- Handle empty overlays, invalid averaging windows, and overflowed estimates.
- Report occupied ports clearly and close live streams when the server stops.
- Preserve keyboard-selected chart values during overlay updates.
- Remove the TUI code and its `textual` and `plotext` dependencies.

## [v0.8.6](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.8.6) - 2026-07-30

<small>[Compare with v0.8.5](https://github.com/MolarVerse/PQEnalyzer/compare/v0.8.5...v0.8.6)</small>

### Docs

- update changelog ([02425a3](https://github.com/MolarVerse/PQEnalyzer/commit/02425a3d01ab9296dd8dbd66c4bd035dfe1512e2) by github-actions[bot]).

### Bug Fixes

- delegate PQ info parsing to PQAnalysis (#95) ([6f6efa8](https://github.com/MolarVerse/PQEnalyzer/commit/6f6efa8ccb6be2ba783f68ee8faae12a0bfca238) by Josef M. Gallmetzer).

## [v0.8.5](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.8.5) - 2026-07-28

<small>[Compare with v0.8.4](https://github.com/MolarVerse/PQEnalyzer/compare/v0.8.4...v0.8.5)</small>

### Docs

- clarify installed quick start ([85c3de3](https://github.com/MolarVerse/PQEnalyzer/commit/85c3de3301bf4bb2fb9fe4f4898e052878333cac) by Josef M. Gallmetzer).
- fix README logo rendering ([0fb9fef](https://github.com/MolarVerse/PQEnalyzer/commit/0fb9fef6f8b7f95f84ffd1fa4826241df318aa39) by Josef M. Gallmetzer).
- tighten project documentation (#91) ([2699e5f](https://github.com/MolarVerse/PQEnalyzer/commit/2699e5ffc950b77b6bc29648e5b33db85baed8a8) by Josef M. Gallmetzer).
- update changelog ([1d0038e](https://github.com/MolarVerse/PQEnalyzer/commit/1d0038e802156e047a77f76f786a78cd9d32b54f) by github-actions[bot]).

### Bug Fixes

- clarify default gui usage (#92) ([576147c](https://github.com/MolarVerse/PQEnalyzer/commit/576147c7850ba0c135ea5a9b6de1303d6e7f0f28) by Josef M. Gallmetzer).
- fall back when native file watching fails (#90) ([734612a](https://github.com/MolarVerse/PQEnalyzer/commit/734612a9217811f37a902c42929ae963ad2e423e) by Josef M. Gallmetzer).

### Performance Improvements

- speed up focused plot interactions (#94) ([f3ccf09](https://github.com/MolarVerse/PQEnalyzer/commit/f3ccf09b04b421ee26e22c2d2ca638ed41bd2a2a) by Josef M. Gallmetzer).
- speed up dashboard redraws (#93) ([51b9f2e](https://github.com/MolarVerse/PQEnalyzer/commit/51b9f2e9e007db7d348cdfac3a34420547ccb5b2) by Josef M. Gallmetzer).

## [v0.8.4](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.8.4) - 2026-07-23

<small>[Compare with v0.8.3](https://github.com/MolarVerse/PQEnalyzer/compare/v0.8.3...v0.8.4)</small>

### Docs

- correct v0.8.3 changelog ([3d92b1a](https://github.com/MolarVerse/PQEnalyzer/commit/3d92b1a02d2d8d06c2389b785add1da55e98e41f) by Josef M. Gallmetzer).
- update changelog ([e5a0fd8](https://github.com/MolarVerse/PQEnalyzer/commit/e5a0fd8576f7f3564e9abf46dcf54bc4b1bf1290) by github-actions[bot]).

### Features

- plot pq optimizer output (#85) ([381911e](https://github.com/MolarVerse/PQEnalyzer/commit/381911e391e3e3c8a6a55085ceef068697ff7c8d) by Josef M. Gallmetzer).

### Bug Fixes

- handle unitless qmcfc parameters (#87) ([fc0c5e3](https://github.com/MolarVerse/PQEnalyzer/commit/fc0c5e3b1899622305f5353e20cef4ce96c913fb) by Josef M. Gallmetzer).
- share dashboard time range ([1828ee8](https://github.com/MolarVerse/PQEnalyzer/commit/1828ee801f863ab31ec30552aeb9d9baa87abd02) by Josef M. Gallmetzer).
- keep input file colors stable ([38d1689](https://github.com/MolarVerse/PQEnalyzer/commit/38d1689620519c564749aee86c10bc0a3ec58496) by Josef M. Gallmetzer).
- support single-column pq info rows ([f32b5c6](https://github.com/MolarVerse/PQEnalyzer/commit/f32b5c6d4e54168e2f8408ec77b0e7065aaed7b8) by Josef M. Gallmetzer).
- allow missing multi-file parameters ([33ca2be](https://github.com/MolarVerse/PQEnalyzer/commit/33ca2be13013a4e31262abab93f525b656437ede) by Josef M. Gallmetzer).

### Tests

- cover single-column info in gui and tui ([443e205](https://github.com/MolarVerse/PQEnalyzer/commit/443e20594a8ba9cece41aaa00ca2ac7062f64e5c) by Josef M. Gallmetzer).

## [v0.8.3](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.8.3) - 2026-06-22

<small>[Compare with v0.8.2](https://github.com/MolarVerse/PQEnalyzer/compare/v0.8.2...v0.8.3)</small>

### Docs

- update usage docs and TUI help ([75d63be](https://github.com/MolarVerse/PQEnalyzer/commit/75d63beedebe3be9dd991a5b411176eec5f0c0ee) by Josef M. Gallmetzer).

## [v0.8.2](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.8.2) - 2026-06-19

<small>[Compare with v0.8.1](https://github.com/MolarVerse/PQEnalyzer/compare/v0.8.1...v0.8.2)</small>

### Docs

- update changelog ([3a7e86d](https://github.com/MolarVerse/PQEnalyzer/commit/3a7e86de8ae8a406d9b1c29ed7224c9d94ea317b) by github-actions[bot]).

## [v0.8.1](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.8.1) - 2026-06-15

<small>[Compare with v0.8.0](https://github.com/MolarVerse/PQEnalyzer/compare/v0.8.0...v0.8.1)</small>

## [v0.8.0](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.8.0) - 2026-06-12

<small>[Compare with v0.7.0](https://github.com/MolarVerse/PQEnalyzer/compare/v0.7.0...v0.8.0)</small>

### Continuous Integration

- remove develop push trigger ([49c6e65](https://github.com/MolarVerse/PQEnalyzer/commit/49c6e65e0379b2f03ba41c57c7413ad39e801ece) by Josef M. Gallmetzer).

### Docs

- improve inline documentation ([f7b7257](https://github.com/MolarVerse/PQEnalyzer/commit/f7b725728d7fdafdf8784bb41bf581a947fdb41b) by Josef M. Gallmetzer).

### Features

- sync plot theme with gui appearance ([fbcf7a8](https://github.com/MolarVerse/PQEnalyzer/commit/fbcf7a8710a1939f5fba45aeca9f5ebe432e7313) by Josef M. Gallmetzer).
- color runtime log levels ([2a9077d](https://github.com/MolarVerse/PQEnalyzer/commit/2a9077daf8d7818936ac09ee439c74228c8b7c0b) by Josef M. Gallmetzer).

### Bug Fixes

- use self-correlation mean ([3b65c2e](https://github.com/MolarVerse/PQEnalyzer/commit/3b65c2e7f06ac45ad71010c709e8e297b171c318) by Josef M. Gallmetzer).
- route runtime messages through logging ([fbe3113](https://github.com/MolarVerse/PQEnalyzer/commit/fbe311359bf68e2867bf57df94e93afb84b57909) by Josef M. Gallmetzer).
- harden gui controls ([1e9ffd0](https://github.com/MolarVerse/PQEnalyzer/commit/1e9ffd0820862f6005866376502eff8558a6dfb3) by Josef M. Gallmetzer).
- normalize autocorrelation (#42) ([451a7dd](https://github.com/MolarVerse/PQEnalyzer/commit/451a7dd77c026fd0e3e65108401dd4eef95d9472) by Josef M. Gallmetzer).

### Tests

- add gui e2e smoke tests ([c87cdd5](https://github.com/MolarVerse/PQEnalyzer/commit/c87cdd5e9175b7e2f90d148c50ce671612435158) by Josef M. Gallmetzer).

## [v0.7.0](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.7.0) - 2024-08-09

<small>[Compare with v0.6.2](https://github.com/MolarVerse/PQEnalyzer/compare/v0.6.2...v0.7.0)</small>

## [v0.6.2](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.6.2) - 2024-06-07

<small>[Compare with v0.6.1](https://github.com/MolarVerse/PQEnalyzer/compare/v0.6.1...v0.6.2)</small>

### Continuous Integration

- Update release workflow to include Python distribution publishing to PyPI and Changelog.md ([7c1b774](https://github.com/MolarVerse/PQEnalyzer/commit/7c1b7743947ef92cdfff8eca466752f619129b3a) by Josef M. Gallmetzer).

## [v0.6.1](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.6.1) - 2024-06-06

<small>[Compare with v0.6.0](https://github.com/MolarVerse/PQEnalyzer/compare/v0.6.0...v0.6.1)</small>

### Bug Fixes

- SIGINT no stacktrace and vi_mode activated ([242507f](https://github.com/MolarVerse/PQEnalyzer/commit/242507f8981700e211a02e22e1722fae22183ad6) by Josef M. Gallmetzer).
- update pyproject.toml ([70248ff](https://github.com/MolarVerse/PQEnalyzer/commit/70248ff209fe903579d787e6eb040089a650c5f1) by Josef M. Gallmetzer).

## [v0.6.0](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.6.0) - 2024-06-06

<small>[Compare with v0.5.1](https://github.com/MolarVerse/PQEnalyzer/compare/v0.5.1...v0.6.0)</small>

### Features

- Remove unused "argparser" dependency from pyproject.toml ([1fccf73](https://github.com/MolarVerse/PQEnalyzer/commit/1fccf736078650fd482a6323388c88cfae4e552d) by Josef M. Gallmetzer).
- Terminal plot working ([6bed8f1](https://github.com/MolarVerse/PQEnalyzer/commit/6bed8f18f178efea1b0dcdb10d00f0ce858ad607) by Josef M. Gallmetzer).
- Included argcomplete to autocomplete parser features ([f693b8e](https://github.com/MolarVerse/PQEnalyzer/commit/f693b8e6bb1b216d11062469590b9b77c34884ef) by Josef M. Gallmetzer).
- Terminal plotting feature init ([5006007](https://github.com/MolarVerse/PQEnalyzer/commit/50060072823def888801b2d923044a0f689318ed) by Josef M. Gallmetzer).

## [v0.5.1](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.5.1) - 2024-05-31

<small>[Compare with v0.5.0](https://github.com/MolarVerse/PQEnalyzer/compare/v0.5.0...v0.5.1)</small>

## [v0.5.0](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.5.0) - 2024-05-30

<small>[Compare with v0.4.0](https://github.com/MolarVerse/PQEnalyzer/compare/v0.4.0...v0.5.0)</small>

### Features

- replot feature implemented - not working properly ([af31546](https://github.com/MolarVerse/PQEnalyzer/commit/af31546489f7577b0e45c2fba951425fe292eec5) by Josef M. Gallmetzer).

## [v0.4.0](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.4.0) - 2024-05-21

<small>[Compare with v0.3.1](https://github.com/MolarVerse/PQEnalyzer/compare/v0.3.1...v0.4.0)</small>

## [v0.3.1](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.3.1) - 2024-05-18

<small>[Compare with v0.3.0](https://github.com/MolarVerse/PQEnalyzer/compare/v0.3.0...v0.3.1)</small>

## [v0.3.0](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.3.0) - 2024-05-13

<small>[Compare with v0.2.0](https://github.com/MolarVerse/PQEnalyzer/compare/v0.2.0...v0.3.0)</small>

## [v0.2.0](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.2.0) - 2024-05-03

<small>[Compare with v0.1.6](https://github.com/MolarVerse/PQEnalyzer/compare/v0.1.6...v0.2.0)</small>

## [v0.1.6](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.1.6) - 2024-05-03

<small>[Compare with v0.1.5](https://github.com/MolarVerse/PQEnalyzer/compare/v0.1.5...v0.1.6)</small>

## [v0.1.5](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.1.5) - 2024-04-30

<small>[Compare with v0.1.4](https://github.com/MolarVerse/PQEnalyzer/compare/v0.1.4...v0.1.5)</small>

## [v0.1.4](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.1.4) - 2024-04-29

<small>[Compare with v0.1.3](https://github.com/MolarVerse/PQEnalyzer/compare/v0.1.3...v0.1.4)</small>

## [v0.1.3](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.1.3) - 2024-04-29

<small>[Compare with v0.1.2](https://github.com/MolarVerse/PQEnalyzer/compare/v0.1.2...v0.1.3)</small>

## [v0.1.2](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.1.2) - 2024-04-26

<small>[Compare with v0.1.1](https://github.com/MolarVerse/PQEnalyzer/compare/v0.1.1...v0.1.2)</small>

## [v0.1.1](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.1.1) - 2024-04-22

<small>[Compare with v0.1.0](https://github.com/MolarVerse/PQEnalyzer/compare/v0.1.0...v0.1.1)</small>

## [v0.1.0](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.1.0) - 2024-04-19

<small>[Compare with v0.0.1](https://github.com/MolarVerse/PQEnalyzer/compare/v0.0.1...v0.1.0)</small>

## [v0.0.1](https://github.com/MolarVerse/PQEnalyzer/releases/tag/v0.0.1) - 2023-11-18

<small>[Compare with first commit](https://github.com/MolarVerse/PQEnalyzer/compare/462b823618268c3f56be12c8c0f71a7ff71122ac...v0.0.1)</small>
