import { describe, expect, it } from "vitest";
import { DARK_CHART, LIGHT_CHART, chartTheme } from "./chartTheme";

function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

describe("chart themes", () => {
  it("picks the palette for the resolved scheme", () => {
    expect(chartTheme("light")).toBe(LIGHT_CHART);
    expect(chartTheme("dark")).toBe(DARK_CHART);
  });

  it("keeps the same series count and overlay keys in both themes", () => {
    expect(DARK_CHART.series).toHaveLength(LIGHT_CHART.series.length);
    expect(Object.keys(DARK_CHART.overlays)).toEqual(Object.keys(LIGHT_CHART.overlays));
  });

  for (const theme of [LIGHT_CHART, DARK_CHART]) {
    it(`keeps lines and text readable on the ${theme === DARK_CHART ? "dark" : "light"} background`, () => {
      expect(contrast(theme.ink, theme.background)).toBeGreaterThanOrEqual(4.5);
      expect(contrast(theme.muted, theme.background)).toBeGreaterThanOrEqual(3);
      for (const color of theme.series) expect(contrast(color, theme.background)).toBeGreaterThanOrEqual(3);
      for (const style of Object.values(theme.overlays)) {
        expect(contrast(style.color, theme.background)).toBeGreaterThanOrEqual(3);
      }
    });
  }
});
