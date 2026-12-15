import { useEffect, useState } from "react";
import {
  fetchHistogram,
  fetchOverlays,
  fetchSeries,
  fetchSummary,
  type HistogramResponse,
  type OverlayFlags,
  type OverlayItem,
  type SeriesResponse,
  type SummaryResponse,
  type FileView,
  ALL_FILES,
} from "../api";
import type { Mode } from "../mode";

/**
 * Load the selected chart directly; each endpoint can succeed on its own.
 */
export function useParameterData(
  focus: string | null,
  flags: OverlayFlags,
  windowSize: string,
  bins: string,
  mode: Mode,
  generation: number,
  view: FileView = ALL_FILES,
) {
  const viewKey = `${view.exclude.join(",")}|${view.split}`;
  const [series, setSeries] = useState<SeriesResponse | null>(null);
  const [overlays, setOverlays] = useState<OverlayItem[]>([]);
  const [histogram, setHistogram] = useState<HistogramResponse | null>(null);
  const [summary, setSummary] = useState<SummaryResponse | null>(null);
  const [overlayError, setOverlayError] = useState<string | null>(null);
  const [summaryError, setSummaryError] = useState<string | null>(null);
  const [overlaysLoading, setOverlaysLoading] = useState(false);
  const [seriesError, setSeriesError] = useState<string | null>(null);
  const [histogramError, setHistogramError] = useState<string | null>(null);

  // Keep previous data across generation bumps; clear only on focus/view change.
  useEffect(() => {
    setSummary(null);
    setSeries(null);
    setOverlays([]);
    setHistogram(null);
  }, [focus, viewKey]);

  useEffect(() => {
    let active = true;
    setSummaryError(null);
    if (focus) {
      fetchSummary(focus, view)
        .then((loaded) => { if (active) setSummary(loaded); })
        .catch((error: unknown) => {
          if (active) setSummaryError(error instanceof Error ? error.message : String(error));
        });
    }
    return () => { active = false; };
  }, [focus, generation, viewKey]);

  useEffect(() => {
    let active = true;
    setSeriesError(null);
    if (!focus || mode !== "series") {
      return () => { active = false; };
    }
    fetchSeries(focus, view)
      .then((loaded) => { if (active) setSeries(loaded); })
      .catch((error: unknown) => {
        if (active) setSeriesError(error instanceof Error ? error.message : String(error));
      });
    return () => { active = false; };
  }, [focus, mode, generation, viewKey]);

  useEffect(() => {
    let active = true;
    setOverlayError(null);
    // Load overlays together with the series: one round trip instead of two.
    if (!focus || mode !== "series" || !Object.values(flags).some(Boolean)) {
      setOverlays([]);
      setOverlaysLoading(false);
      return () => { active = false; };
    }
    setOverlaysLoading(true);
    fetchOverlays(focus, flags, windowSize, view)
      .then((loaded) => {
        if (active) {
          setOverlays(loaded.overlays);
          setOverlaysLoading(false);
        }
      })
      .catch((error: unknown) => {
        if (active) {
          setOverlayError(error instanceof Error ? error.message : String(error));
          setOverlaysLoading(false);
        }
      });
    return () => { active = false; };
  }, [focus, mode, flags, windowSize, generation, viewKey]);

  useEffect(() => {
    let active = true;
    setHistogramError(null);
    if (focus && mode === "histogram") {
      fetchHistogram(focus, bins, view)
        .then((loaded) => { if (active) setHistogram(loaded); })
        .catch((error: unknown) => {
          if (active) setHistogramError(error instanceof Error ? error.message : String(error));
        });
    }
    return () => { active = false; };
  }, [focus, mode, bins, generation, viewKey]);

  const focusedSeries = series?.parameter === focus ? series : null;
  return {
    series: focusedSeries,
    overlays,
    overlaysLoading,
    histogram: histogram?.parameter === focus ? histogram : null,
    summary: summary?.parameter === focus ? summary : null,
    summaryError,
    overlayError,
    error: focus ? (mode === "series" ? seriesError : histogramError) : null,
    // Show the skeleton on the first render, before the fetch effect runs.
    seriesLoading: Boolean(focus && mode === "series" && !focusedSeries && !seriesError),
  };
}
