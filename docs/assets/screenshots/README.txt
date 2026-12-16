PQEnalyzer screenshots

Browser captures, 2026-12-16, PQEnalyzer 0.16.0
Input: examples/md-01.en followed by examples/md-02.en, with matching .info:
  pqenalyzer web examples/md-01.en examples/md-02.en --no-open
Captured with headless Chromium on Linux. Each view exists as -light.png and
-dark.png (theme set with the browser color scheme and the 'pq-theme' key).
Files are 256-color PNGs to keep them small.

dashboard-*: initial dashboard, 1280 x 800.
series-analysis-*: TEMPERATURE, Series, Mean selected, Analysis open, 1280 x 800.
histogram-*: TEMPERATURE, Histogram, Mean guide on, Options open, 1280 x 800.
phone-series-*: TEMPERATURE, Series, Mean selected, 390 x 844.

In the manual, give the light image the class only-light and the dark image
only-dark; the page then shows the one that matches its theme.

desktop.png: Tkinter controls, 2026-12-16, PQEnalyzer 0.16.0 from PyPI with
examples/md-01.en and md-02.en. Captured on Linux in Xvfb with a Tk build that
uses Xft and IBM Plex Mono installed; 256-color PNG.

The scientific comparison figure is generated separately by
docs/examples/plot_analysis.py.
