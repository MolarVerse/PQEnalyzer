import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  ALL_FILES,
  type FileView,
  type HistogramResponse,
  type OverlayFlags,
  type OverlayItem,
  type SeriesResponse,
  type SummaryResponse,
} from "../api";
import type { Mode } from "../mode";
import { useParameterData } from "./useParameterData";

(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true;

interface Deferred<T> {
  promise: Promise<T>;
  resolve: (value: T) => void;
}

function deferred<T>(): Deferred<T> {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((res) => {
    resolve = res;
  });
  return { promise, resolve };
}

function jsonResponse(body: unknown): Response {
  return new Response(JSON.stringify(body), { status: 200 });
}

function makeSeries(parameter: string, values: number[]): SeriesResponse {
  return {
    parameter,
    unit: "K",
    label: `${parameter} (K)`,
    time_label: "Simulation Time",
    time_unit: "ps",
    source_count: 1,
    series: [
      {
        label: "All data",
        rows: values.length,
        downsampled: false,
        min: Math.min(...values),
        max: Math.max(...values),
        time: values.map((_, i) => i),
        values,
      },
    ],
  };
}

function makeSummary(parameter: string, mean: number): SummaryResponse {
  return {
    parameter,
    unit: "K",
    label: `${parameter} (K)`,
    kind: "observable",
    combined: {
      label: "All data",
      rows: 2,
      latest: mean,
      mean,
      median: mean,
      std: 0,
      min: mean,
      max: mean,
      drift: 0,
    },
  };
}

function makeOverlay(values: number[]): OverlayItem {
  return {
    key: "mean",
    label: "Mean",
    axis: "time",
    time: values.map((_, i) => i),
    values,
  };
}

function makeHistogram(parameter: string, counts: number[]): HistogramResponse {
  return {
    parameter,
    unit: "K",
    label: `${parameter} (K)`,
    edges: [0, 1, 2],
    series: [{ label: "All data", rows: counts.reduce((a, b) => a + b, 0), counts }],
    guides: [],
    kde: [],
  };
}

interface ProbeProps {
  focus: string | null;
  flags: OverlayFlags;
  mode: Mode;
  generation: number;
  view?: FileView;
}

const WITH_MEAN: OverlayFlags = {
  mean: true,
  median: false,
  cumulative_average: false,
  autocorrelation: false,
  running_average: false,
};

let latest: ReturnType<typeof useParameterData> | null = null;

function Probe({ focus, flags, mode, generation, view = ALL_FILES }: ProbeProps) {
  latest = useParameterData(focus, flags, "", "", mode, generation, view);
  return null;
}

let container: HTMLDivElement;
let root: Root | null = null;
let pending: Record<string, Deferred<Response>[]>;

function nextPending(prefix: string): Deferred<Response> {
  const item = pending[prefix]?.shift();
  if (!item) throw new Error(`No pending request for ${prefix}`);
  return item;
}

beforeEach(() => {
  latest = null;
  pending = {
    "/api/summary": [],
    "/api/series": [],
    "/api/overlays": [],
    "/api/histogram": [],
  };
  vi.stubGlobal("fetch", vi.fn((input: string) => {
    const url = String(input);
    const key = Object.keys(pending).find((prefix) => url.startsWith(prefix));
    const entry = deferred<Response>();
    if (key) pending[key].push(entry);
    return entry.promise;
  }));
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(() => {
  act(() => root?.unmount());
  root = null;
  container.remove();
  vi.unstubAllGlobals();
});

describe("useParameterData", () => {
  it("keeps previous series, summary, and overlays across a generation bump", async () => {
    const series1 = makeSeries("TEMPERATURE", [300, 301]);
    const summary1 = makeSummary("TEMPERATURE", 300.5);
    const overlay1 = makeOverlay([300.5, 300.5]);

    await act(async () => {
      root?.render(<Probe focus="TEMPERATURE" flags={WITH_MEAN} mode="series" generation={1} />);
    });
    expect(latest?.seriesLoading).toBe(true);

    await act(async () => {
      nextPending("/api/summary").resolve(jsonResponse(summary1));
      nextPending("/api/series").resolve(jsonResponse(series1));
      nextPending("/api/overlays").resolve(jsonResponse({ overlays: [overlay1] }));
      await new Promise((resolve) => setTimeout(resolve, 0));
    });

    expect(latest?.series).toEqual(series1);
    expect(latest?.summary).toEqual(summary1);
    expect(latest?.overlays).toEqual([overlay1]);
    expect(latest?.seriesLoading).toBe(false);

    // Bump generation while the next fetches are still in flight.
    await act(async () => {
      root?.render(<Probe focus="TEMPERATURE" flags={WITH_MEAN} mode="series" generation={2} />);
    });

    expect(latest?.series).toEqual(series1);
    expect(latest?.summary).toEqual(summary1);
    expect(latest?.overlays).toEqual([overlay1]);
    expect(latest?.seriesLoading).toBe(false);

    const series2 = makeSeries("TEMPERATURE", [300, 301, 305]);
    const summary2 = makeSummary("TEMPERATURE", 302);
    const overlay2 = makeOverlay([302, 302, 302]);

    await act(async () => {
      nextPending("/api/summary").resolve(jsonResponse(summary2));
      nextPending("/api/series").resolve(jsonResponse(series2));
      nextPending("/api/overlays").resolve(jsonResponse({ overlays: [overlay2] }));
      await new Promise((resolve) => setTimeout(resolve, 0));
    });

    expect(latest?.series).toEqual(series2);
    expect(latest?.summary).toEqual(summary2);
    expect(latest?.overlays).toEqual([overlay2]);
  });

  it("keeps previous histogram and summary across a generation bump", async () => {
    const hist1 = makeHistogram("TEMPERATURE", [3, 5]);
    const summary1 = makeSummary("TEMPERATURE", 300);

    await act(async () => {
      root?.render(<Probe focus="TEMPERATURE" flags={WITH_MEAN} mode="histogram" generation={1} />);
    });
    await act(async () => {
      nextPending("/api/summary").resolve(jsonResponse(summary1));
      nextPending("/api/histogram").resolve(jsonResponse(hist1));
      await new Promise((resolve) => setTimeout(resolve, 0));
    });

    expect(latest?.histogram).toEqual(hist1);
    expect(latest?.summary).toEqual(summary1);

    await act(async () => {
      root?.render(<Probe focus="TEMPERATURE" flags={WITH_MEAN} mode="histogram" generation={2} />);
    });

    expect(latest?.histogram).toEqual(hist1);
    expect(latest?.summary).toEqual(summary1);

    const hist2 = makeHistogram("TEMPERATURE", [4, 7]);
    const summary2 = makeSummary("TEMPERATURE", 301);
    await act(async () => {
      nextPending("/api/summary").resolve(jsonResponse(summary2));
      nextPending("/api/histogram").resolve(jsonResponse(hist2));
      await new Promise((resolve) => setTimeout(resolve, 0));
    });

    expect(latest?.histogram).toEqual(hist2);
    expect(latest?.summary).toEqual(summary2);
  });

  it("clears previous data when focus or file view changes", async () => {
    const series1 = makeSeries("TEMPERATURE", [300, 301]);
    const summary1 = makeSummary("TEMPERATURE", 300.5);
    const overlay1 = makeOverlay([300.5, 300.5]);

    await act(async () => {
      root?.render(<Probe focus="TEMPERATURE" flags={WITH_MEAN} mode="series" generation={1} />);
    });
    await act(async () => {
      nextPending("/api/summary").resolve(jsonResponse(summary1));
      nextPending("/api/series").resolve(jsonResponse(series1));
      nextPending("/api/overlays").resolve(jsonResponse({ overlays: [overlay1] }));
      await new Promise((resolve) => setTimeout(resolve, 0));
    });

    // Changing the file view clears previous data while refetching.
    await act(async () => {
      root?.render(
        <Probe
          focus="TEMPERATURE"
          flags={WITH_MEAN}
          mode="series"
          generation={1}
          view={{ exclude: [0], split: false }}
        />,
      );
    });
    expect(latest?.series).toBeNull();
    expect(latest?.summary).toBeNull();
    expect(latest?.overlays).toEqual([]);
    expect(latest?.seriesLoading).toBe(true);

    await act(async () => {
      nextPending("/api/summary").resolve(jsonResponse(summary1));
      nextPending("/api/series").resolve(jsonResponse(series1));
      nextPending("/api/overlays").resolve(jsonResponse({ overlays: [overlay1] }));
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
    expect(latest?.series).toEqual(series1);

    // Changing focus clears previous data while refetching.
    await act(async () => {
      root?.render(
        <Probe
          focus="PRESSURE"
          flags={WITH_MEAN}
          mode="series"
          generation={1}
          view={{ exclude: [0], split: false }}
        />,
      );
    });
    expect(latest?.series).toBeNull();
    expect(latest?.summary).toBeNull();
    expect(latest?.overlays).toEqual([]);
    expect(latest?.seriesLoading).toBe(true);
  });
});
