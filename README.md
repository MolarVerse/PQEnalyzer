# <img src="docs/_static/pq-logo.png" alt="PQ logo" width="48"> PQEnalyzer

Inspect simulation output: time series, distributions and autocorrelation.

**Desktop (Tkinter) is the default.** Choose the interface when launching:

| Interface | Command |
| --- | --- |
| Desktop (default) | `pqenalyzer simulation.en` |
| Browser | `pqenalyzer web simulation.en` |

<img src="docs/assets/screenshots/desktop.png" alt="Default Tkinter desktop controls for temperature, statistics and plot windows" width="280">

![Browser temperature series with the Analysis controls open](docs/assets/screenshots/series-analysis-light.png)

## Open your data

Python 3.10+. PQ energy files with a column header use its names and units. For older files, keep the matching `.info` beside them.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install PQEnalyzer
```

| Browser action | Control |
| --- | --- |
| Choose a quantity | Dashboard tile or `Ctrl/Cmd+K` |
| Inspect or analyze | Hover the chart; open **Analysis** |
| See the distribution | **Histogram** in the switch beside the chart title, or `2` |
| Pause live updates | **Auto** in the header |
| Light or dark | Theme button in the header: System, Light or Dark |

On desktop and in the browser, several files form **one dataset** for every chart and analysis. Separate time segments join in time order; overlapping files keep command-line order.
PQEnalyzer reads the original files; no conversion is needed.

[Visual guide](https://molarverse.github.io/PQEnalyzer/getting-started.html) ·
[Methods](https://molarverse.github.io/PQEnalyzer/analysis.html) ·
[Cluster / home VPN](https://molarverse.github.io/PQEnalyzer/remote-access.html)

Parsing uses [PQAnalysis](https://github.com/MolarVerse/PQAnalysis).
