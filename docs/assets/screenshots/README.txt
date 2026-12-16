PQEnalyzer browser captures, 2026-10-06

Source: origin/main at 9d3ce6ee3c83b2d43bf5d284f419703604a61a3a.
Input: examples/md-01.en followed by examples/md-02.en, with matching .info.
Viewport: 1280 x 800. Captures show the bundled browser interface unchanged.
They predate 0.16.0: the header still has the Series/Histogram tabs and the
"watching" indicator. Recapture with the same input and viewport.

dashboard.png: initial dashboard.
series-analysis.png: TEMPERATURE, Series, mean selected, Analysis open.
histogram.png: TEMPERATURE, Histogram, mean guide selected, Options open.

The scientific comparison figure is generated separately by
docs/examples/plot_analysis.py.

desktop.png: default Tkinter controls, captured on macOS on 2026-10-06.
Source: origin/main at 13ad0bab5fb96747a7a2801e18f21899cdee2f9c;
desktop runtime code matches v0.10.0. Input: examples/md-02.en with .info.
Launched without a mode argument, using an isolated preferences directory.
Original window capture, including title and all controls; no image edits.
