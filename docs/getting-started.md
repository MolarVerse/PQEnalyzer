# Use the GUI

| Interface | Command |
| --- | --- |
| [Desktop (Tkinter, default)](#desktop-default) | `pqenalyzer simulation.en` |
| [Browser](#browser) | `pqenalyzer web simulation.en` |

## Desktop (default)

```bash
pqenalyzer simulation.en
```

`pqenalyzer gui simulation.en` is equivalent. A local graphical display is required.

After the window is built, the terminal shows the loaded dataset and how to
stop it:

```text
PQEnalyzer  Desktop
Data   5,000 rows / 1 file
Stop   Close window / Ctrl+C
```

The default `--log-level info` reports when the desktop is ready and closed.
Use `--log-level warning` or `--log-level error` for less output.

```{figure} assets/screenshots/desktop.png
:width: 360px
:alt: Tkinter temperature selector, statistics, time-series overlays and plot buttons

Choose Parameter, select any overlays, then open a plot window.
```

| Control | Action |
| --- | --- |
| **Parameter** | Choose the quantity to plot |
| **Plot** / **Histogram** | Open a separate time-series or distribution window |
| **Statistics** / **Time-series overlays** | Choose guides before plotting, or click an existing plot to edit it |
| **Live Monitor** | Open the grid; double-click a panel to focus it; `f` fits the grid |
| **Files: 60 shown** | Open the file list to hide or show single files (only with two or more files) |
| **Auto-Refresh** | Update every open plot when any loaded file changes |
| **Plot text size** | Make plot labels larger or smaller without resizing the window |
| **Window length (samples)** | Turn on **Running Average**, then enter how many consecutive samples to average. For example, enter `10` to average ten recorded values at a time. A window longer than the data uses all samples; the legend shows the length used. |

If an overlay cannot be drawn, the plot says why in its lower-left corner, for
example **Not drawn: Difference plotting requires shared simulation-time
values.**

Closing a plot window frees its data (about 15 MB per window with 60 files).

To add a mean line to just one window, click inside that plot. Check that
**Editing:** above Statistics names the quantity and plot type you want, then
check **Mean**. Other open plots stay unchanged. When the label says
**Settings for the next plot**, your choices apply to the next plot you open.

On Linux, some Python builds (for example the ones `uv` installs) cannot load
CustomTkinter's icon font. PQEnalyzer then draws ticks and menu arrows as
shapes, so they look the same everywhere.

The main window and the file list work without a mouse. Press Tab to move
from control to control, top to bottom; the focused control gets a dark
outline or blue label. Press Space or Enter to check a box or press a button,
and Up or Down to change **Parameter** or **Plot text size**.

In Plot, Histogram, or Live Monitor, clear **Show legend** in the bottom toolbar
to hide the labels without hiding the curves. Check it to bring the labels back.
You can also press Tab to reach the checkbox and Space to switch it on or off.
With more than eight entries, it starts unchecked. Each window keeps its own
choice when the data refreshes.

To see many restart files as one run, check **Join files** in the same
toolbar. For example, `pqenalyzer run-*.en` then draws one line, `60 files
joined`, in time order instead of 60 lines. Clear it to see each file again.
New windows use your last choice. Until you change it, it starts checked when
more than eight files follow each other in time;
overlapping files such as replicas start unjoined. Statistics always pool
the files either way.

To find out which file a line shows, click the line. It turns bold, the other
lines fade, and a small box shows the file name and the value at that point,
for example `run-17.en` and `293.2 at 4250`. The highlight stays when the
data refreshes. Click an empty part of the plot to clear it. This works in
Plot, Histogram, and Live Monitor.

To look at only a few of many files, click **Files: 60 shown** and clear the
files you do not need. Every open plot updates at once, and the button then
reads, for example, **Files: 5 of 60 shown**. Hidden files are left out of
the lines, curves, and statistics until you show them again. **Show all**
and **Hide all** change the whole list. With exactly two files shown,
**Difference (1 − 2)** works even if you loaded more. PQEnalyzer remembers hidden files by
their full path, so they stay hidden the next time you open them.

To compare two running jobs, run `pqenalyzer first.en second.en` on your desktop
and leave **Auto-Refresh** checked. Either file can grow. **Last data update** shows
when Desktop last loaded a change, not when the simulation last ran. If a row
is incomplete, that file keeps its last good data until the writer finishes
the row. The other files keep updating, and the status names the file, for
example **Could not read run-7.en · Showing its last good data**.
Desktop reads only the rows added since the last update, so a long run stays
quick to refresh. If a file gets shorter or is replaced, for example by a
restart, Desktop reads it again from the start.

Long lines are drawn with at most about 8,000 points that keep every peak and
dip. When you zoom in with the toolbar, the visible part is drawn again from
all samples, so no detail is lost.

Zoom and pan stay in place while Auto-Refresh adds data. Press the toolbar's
Home button to see the whole run again; the view then follows new data.

Desktop raw series and KDEs keep files separate; statistic overlays pool the
files. With many files, an open Histogram recalculates only the KDEs of
files that changed. Long series use a binned KDE that matches the exact curve to
within 0.1 % of its peak and opens in milliseconds instead of seconds. A few
extreme values no longer hide a narrow peak: the curve is sampled finely
enough to show it. **Difference (1 − 2)** subtracts file 2 from file 1 at matching time or
step values, with exactly two files and no interpolation.

## Browser

```bash
pqenalyzer web simulation.en
```

### 1. Choose a quantity

Click a dashboard tile, or search with `Ctrl+K` (`Cmd+K` on macOS).
**Sort** orders the tiles by name or drift.

If the dashboard says **No parameters found**, the file has no parameter
names. Put the matching `.info` file next to each `.en` file and start again.

![Dashboard with one tile per observable and units beside each name](assets/screenshots/dashboard.png)

### 2. Inspect the series

Hover for values. Drag to zoom; double-click to reset.
Open **Analysis** to select a mean, average or autocorrelation.

![Temperature series and the Analysis panel with reference, trend and correlation choices](assets/screenshots/series-analysis.png)

**Mean (all)** includes every finite value. Its `±` is the estimated standard error.
**Autocorrelation** shows the sequence correlated with itself, against lag in samples.
The MSER cut is a proposed transient boundary; summaries still use all data.
[Method definitions](analysis.md).

### Work with many files

With several files, for example `pqenalyzer web run-*.en`, the series shows
one combined line. Hover it to see which file a point comes from: the tooltip
names it, for example `run-17.en 329.1`.

Click **Files: 60 shown** beside the Series/Histogram switch to open the file
list:

- Clear a file to leave it out of the chart, histogram, statistics and
  dashboard. The button then reads, for example, **Files: 3 of 60 shown**.
- **Show all** and **Hide all** change the whole list.
- **Show files separately** draws one line per file, which helps compare
  replicas or spot one bad restart.

The browser remembers hidden files and the separate view for these paths.

### 3. Inspect the distribution

Choose **Histogram** in the switch beside the chart title. **Options** controls
bins, reference lines and KDE.

![Temperature histogram with bin and density options open](assets/screenshots/histogram.png)

| Control | Action |
| --- | --- |
| **All** / `Esc` | Return to the dashboard; first `Esc` leaves an active input or panel |
| **Series** / **Histogram** switch, or `1` / `2` | Change chart type. The switch sits in the row with the title, next to **Sort** on the dashboard and **Analysis** or **Options** on a chart |
| **Analysis** / **Options**, or `o` | Show chart controls |
| Left/Right arrows, `Home`, `End` | Inspect a focused chart without a mouse |
| **Auto** in the header | Pause or resume auto-refresh |
| Refresh icon beside **Analysis** | Read the files once. Shown in Series only while auto-refresh is paused |
| Status in the header | Show the health checks |
| Download icon (Series) | Save the chart as PNG |
| `?` | Show all shortcuts |

### Live updates

Auto-refresh is on at start: charts update when a loaded file changes.
Press **Auto** in the header to pause it. While it is paused, a notice says
when files changed on disk; press **Refresh** there or the refresh icon to
load them.

### Light and dark

The browser view follows your system setting. Press the theme button at the
right end of the header (monitor, sun or moon icon) to move to the next of
**System**, **Light** and **Dark**. Charts switch too. The choice is saved in
this browser and shared with other PQ apps on the same address. A downloaded
chart PNG uses the theme you see on screen; switch to **Light** first for a
white figure. The desktop interface is always light.

### Phones

On a narrow screen the header keeps search, **Auto**, help and the theme
button. With several files, the **Files** button moves to its own line below
the Series/Histogram switch.

## Install and open

Python 3.10+. In a new environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install PQEnalyzer
```

Keep `simulation.info` beside `simulation.en`. Browser mode opens
<http://127.0.0.1:8766>. In the browser, multiple files form one dataset. Separate time segments join in time order; overlapping files keep command-line order:

```bash
pqenalyzer web md-01.en md-02.en
```

No file conversion is needed.

## Server startup

```bash
pqenalyzer web --no-open simulation.en
```

Once the server is ready, an interactive terminal shows the PQEnalyzer
wordmark, version, browser address, dataset size and stop key. Redirected
standard output keeps the same facts in a compact four-line form:

```text
PQEnalyzer  Web
Data   5,000 rows / 1 file
Open   http://127.0.0.1:8766
Stop   Ctrl+C
```

Open the printed URL; `--no-open` skips opening a browser automatically.
Keep the terminal running. Press `Ctrl+C` to stop the server.
The heading and URL use the PQ accent in a capable terminal. `NO_COLOR=1`
disables color; redirected output and `TERM=dumb` are plain.

At the default `--log-level info`, the terminal reports server and data
events:

```text
15:22:03 INFO    Server ready.
15:24:10 INFO    Input data changed on disk.
15:24:10 INFO    Refreshed 5,020 rows / 1 file.
15:30:00 INFO    Server stopped.
```

Routine status checks and browser requests stay quiet. Use `--log-level
warning` or `--log-level error` for less output. `--log-level debug` adds
Uvicorn diagnostics and HTTP access records when troubleshooting.
Use `--port 8767` for a different port. On a cluster or home VPN, use the
[SSH / VPN guide](remote-access.md).
