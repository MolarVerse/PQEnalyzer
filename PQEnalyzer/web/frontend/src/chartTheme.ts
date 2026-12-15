import { useResolvedScheme } from "@molarverse/pq-design";

export interface OverlayStyle {
  color: string;
  dash?: string;
  width: number;
}

/** Canvas and SVG charts need concrete colors, so each theme lists them here. */
export interface ChartTheme {
  background: string;
  ink: string;
  inkSoft: string;
  muted: string;
  grid: string;
  tick: string;
  series: string[];
  overlays: Record<string, OverlayStyle>;
}

export const LIGHT_CHART: ChartTheme = {
  background: "#ffffff",
  ink: "#161616",
  inkSoft: "#393939",
  muted: "#6f6f6f",
  grid: "#e0e0e0",
  tick: "#8d8d8d",
  series: ["#0f62fe", "#d12771", "#007d79", "#ba4e00", "#6929c4", "#198038", "#da1e28", "#8e6a00"],
  overlays: {
    mean: { color: "#161616", dash: "6 4", width: 2 },
    median: { color: "#6929c4", dash: "2 3", width: 2 },
    cumulative_average: { color: "#0043ce", dash: "8 4", width: 2 },
    running_average: { color: "#161616", width: 2 },
  },
};

// Hues share one lightness on the dark surface; overlays stay near-ink so they read as instruments.
export const DARK_CHART: ChartTheme = {
  background: "#20252b",
  ink: "#eceff2",
  inkSoft: "#c3cad2",
  muted: "#98a2ad",
  grid: "#2c333b",
  tick: "#76828f",
  series: ["#5b9bff", "#f06fa5", "#2cc5c0", "#ff9a4d", "#b08cff", "#4fc878", "#ff7279", "#d9b23a"],
  overlays: {
    mean: { color: "#eceff2", dash: "6 4", width: 2 },
    median: { color: "#b08cff", dash: "2 3", width: 2 },
    cumulative_average: { color: "#8fbaff", dash: "8 4", width: 2 },
    running_average: { color: "#eceff2", width: 2 },
  },
};

export function chartTheme(scheme: "light" | "dark"): ChartTheme {
  return scheme === "dark" ? DARK_CHART : LIGHT_CHART;
}

export function useChartTheme(): ChartTheme {
  return chartTheme(useResolvedScheme());
}
