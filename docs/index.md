# PQEnalyzer

````{container} pq-hero
Plot the output of a PQ or QMCFC simulation in your browser or in a desktop
window, also while the job is still running.

```{image} assets/screenshots/series-analysis-light.png
:class: only-light
:alt: Browser view of a temperature series with its mean line and the Analysis panel open
```

```{image} assets/screenshots/series-analysis-dark.png
:class: only-dark
:alt: Browser view of a temperature series with its mean line and the Analysis panel open, dark theme
```
````

```bash
python -m pip install PQEnalyzer
pqenalyzer web simulation.en
```

Without `web`, the same command opens the desktop window. Python 3.10 or newer.

```{container} pq-cards
- [**Browser**](getting-started.md#browser)
  Dashboard, series, histogram and autocorrelation.
- [**Desktop**](getting-started.md#desktop)
  Tkinter plot windows and a live monitor.
- [**Your files**](input.md)
  `.en`, `.box` and `.opt`; many files as one run.
- [**Remote access**](remote-access.md)
  Run it beside the data and view it over SSH or VPN.
```

Reference: [charts and uncertainty](analysis.md) ·
[formats, units and file order](input.md#dataset-conventions) ·
[development](development.md)

```{toctree}
:hidden:

getting-started
input
analysis
remote-access
development
```
