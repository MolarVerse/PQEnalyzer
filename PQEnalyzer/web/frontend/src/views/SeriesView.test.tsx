import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { OverlayFlags, OverlayItem, SeriesResponse } from "../api";

(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true;

vi.mock("@molarverse/pq-design", () => ({
  Info: () => null,
  useResolvedScheme: () => "light",
}));

vi.mock("../components/UPlotChart", () => ({
  UPlotChart: ({ datasets }: { datasets: { key: string }[] }) => (
    <div data-testid="uplot-chart" data-keys={datasets.map((item) => item.key).join(",")} />
  ),
}));

import { SeriesView, type SeriesViewProps } from "./SeriesView";

const NO_FLAGS: OverlayFlags = {
  mean: false,
  median: false,
  cumulative_average: false,
  autocorrelation: false,
  running_average: false,
};

const SAMPLE_SERIES: SeriesResponse = {
  parameter: "TEMPERATURE",
  unit: "K",
  label: "TEMPERATURE (K)",
  time_label: "Simulation Time",
  time_unit: "ps",
  source_count: 1,
  series: [
    {
      label: "All data",
      rows: 3,
      downsampled: false,
      min: 300,
      max: 302,
      time: [0, 1, 2],
      values: [300, 301, 302],
    },
  ],
};

const SAMPLE_ACF: OverlayItem = {
  key: "autocorrelation",
  label: "Autocorrelation",
  axis: "lag",
  time: [0, 1, 2],
  values: [1, 0.5, 0.2],
};

function baseProps(overrides: Partial<SeriesViewProps> = {}): SeriesViewProps {
  return {
    focus: "TEMPERATURE",
    unit: "K",
    stale: false,
    autoRefresh: true,
    onRefresh: () => {},
    onBack: () => {},
    seriesLoading: false,
    series: SAMPLE_SERIES,
    overlays: [],
    overlaysLoading: false,
    flags: NO_FLAGS,
    timeLabel: "Simulation Time",
    summary: null,
    overlayError: null,
    toolsOpen: false,
    onToggleTools: () => {},
    ...overrides,
  };
}

let container: HTMLDivElement;
let root: Root | null = null;

beforeEach(() => {
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(() => {
  act(() => root?.unmount());
  root = null;
  container.remove();
});

describe("SeriesView", () => {
  it("shows the skeleton only when no series data is present", () => {
    act(() => {
      root?.render(<SeriesView {...baseProps({ series: null, seriesLoading: true })} />);
    });
    expect(container.querySelector('[aria-label="Loading series"]')).not.toBeNull();
    expect(container.querySelector('[data-testid="uplot-chart"]')).toBeNull();

    act(() => {
      root?.render(<SeriesView {...baseProps({ series: SAMPLE_SERIES, seriesLoading: true })} />);
    });
    expect(container.querySelector('[aria-label="Loading series"]')).toBeNull();
    expect(container.querySelector('[data-testid="uplot-chart"]')).not.toBeNull();
  });

  it("keeps the autocorrelation chart mounted while refreshing existing lag data", () => {
    const acfFlags = { ...NO_FLAGS, autocorrelation: true };
    act(() => {
      root?.render(
        <SeriesView
          {...baseProps({ flags: acfFlags, overlays: [], overlaysLoading: true })}
        />,
      );
    });
    expect(container.textContent).toContain("Calculating…");
    expect(container.querySelector('[data-testid="uplot-chart"]')).toBeNull();

    act(() => {
      root?.render(
        <SeriesView
          {...baseProps({ flags: acfFlags, overlays: [SAMPLE_ACF], overlaysLoading: true })}
        />,
      );
    });
    expect(container.textContent).not.toContain("Calculating…");
    expect(container.querySelector('[data-testid="uplot-chart"]')).not.toBeNull();
  });
});
