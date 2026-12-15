import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import type uPlot from "uplot";
import type { AlignedData } from "uplot";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { LineDataset } from "../charts";

(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true;

const { StubUPlot } = vi.hoisted(() => {
  class StubUPlot {
    static pxRatio = 1;
    static instances: StubUPlot[] = [];
    opts: uPlot.Options;
    data: AlignedData;
    destroyed = false;
    setDataCalls: Array<{ data: AlignedData; resetScales: boolean | undefined }> = [];
    setScaleCalls: Array<{ key: string; min: number; max: number }> = [];
    setSeriesCalls: Array<{ index: number; show: boolean | undefined }> = [];
    bbox = { left: 0, top: 0, width: 700, height: 300 };
    scales: {
      x: { min: number | null; max: number | null };
      y: { min: number | null; max: number | null };
    } = {
      x: { min: 0, max: 10 },
      y: { min: 0, max: 10 },
    };
    select = { left: 0, top: 0, width: 0, height: 0 };
    cursor = { idx: null as number | null };

    constructor(opts: uPlot.Options, data: AlignedData) {
      this.opts = opts;
      this.data = data;
      StubUPlot.instances.push(this);
    }

    setData(data: AlignedData, resetScales?: boolean) {
      this.data = data;
      this.setDataCalls.push({ data, resetScales });
    }

    setScale(key: string, limits: { min: number; max: number }) {
      if (key === "x" || key === "y") {
        this.scales[key] = { min: limits.min, max: limits.max };
      }
      this.setScaleCalls.push({ key, min: limits.min, max: limits.max });
    }

    setSeries(index: number, opts: { show?: boolean }) {
      this.setSeriesCalls.push({ index, show: opts.show });
    }

    setSelect(rect: { left: number; top: number; width: number; height: number }) {
      this.select = rect;
    }

    valToPos(val: number) {
      return val;
    }

    posToVal(pos: number) {
      return pos;
    }

    destroy() {
      this.destroyed = true;
    }
  }

  return { StubUPlot };
});

vi.mock("uplot", () => ({ default: StubUPlot }));
vi.mock("../hooks/useChartSize", () => ({
  useChartSize: (height: number) => ({
    setElement: () => {},
    size: { w: 760, h: height },
  }),
}));

import { UPlotChart } from "./UPlotChart";

const EMPTY_HIDDEN = new Set<string>();

function makeDataset(overrides: Partial<LineDataset> = {}): LineDataset {
  return {
    key: "file-0",
    label: "All data",
    time: [0, 10, 20],
    values: [100, 110, 120],
    color: "#0f62fe",
    width: 1.5,
    endpoint: true,
    ...overrides,
  };
}

let container: HTMLDivElement;
let root: Root | null = null;

beforeEach(() => {
  StubUPlot.instances = [];
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(() => {
  act(() => root?.unmount());
  root = null;
  container.remove();
});

describe("UPlotChart", () => {
  it("reuses uPlot via setData when structure is unchanged and updates scales when unzoomed", () => {
    const initial = [makeDataset()];
    act(() => {
      root?.render(
        <UPlotChart datasets={initial} hidden={EMPTY_HIDDEN} timeLabel="Simulation Time / ps" />,
      );
    });

    expect(StubUPlot.instances).toHaveLength(1);
    const plot = StubUPlot.instances[0];
    expect(plot.destroyed).toBe(false);
    expect(plot.setDataCalls).toHaveLength(0);

    const updated = [makeDataset({ time: [0, 10, 20, 30], values: [100, 110, 120, 200] })];
    act(() => {
      root?.render(
        <UPlotChart datasets={updated} hidden={EMPTY_HIDDEN} timeLabel="Simulation Time / ps" />,
      );
    });

    expect(StubUPlot.instances).toHaveLength(1);
    expect(plot.destroyed).toBe(false);
    expect(plot.setDataCalls).toHaveLength(1);
    expect(plot.setDataCalls[0].resetScales).toBe(false);
    expect(plot.scales.x).toEqual({ min: 0, max: 30 });
    expect(plot.scales.y.max).toBeGreaterThan(200);
  });

  it("keeps the current zoomed x and y scale ranges on setData updates", () => {
    const initial = [makeDataset()];
    act(() => {
      root?.render(
        <UPlotChart datasets={initial} hidden={EMPTY_HIDDEN} timeLabel="Simulation Time / ps" />,
      );
    });

    const plot = StubUPlot.instances[0];
    plot.select = { left: 2, top: 0, width: 10, height: 100 };
    act(() => {
      plot.opts.hooks?.setSelect?.[0]?.(plot as unknown as uPlot);
    });

    expect(plot.scales.x).toEqual({ min: 2, max: 12 });
    const zoomedY = { ...plot.scales.y };
    plot.setScaleCalls.length = 0;

    const updated = [makeDataset({ time: [0, 10, 20, 30], values: [100, 110, 120, 500] })];
    act(() => {
      root?.render(
        <UPlotChart datasets={updated} hidden={EMPTY_HIDDEN} timeLabel="Simulation Time / ps" />,
      );
    });

    expect(StubUPlot.instances).toHaveLength(1);
    expect(plot.destroyed).toBe(false);
    expect(plot.setDataCalls).toHaveLength(1);
    expect(plot.setDataCalls[0].resetScales).toBe(false);
    expect(plot.setScaleCalls).toHaveLength(0);
    expect(plot.scales.x).toEqual({ min: 2, max: 12 });
    expect(plot.scales.y).toEqual(zoomedY);

    // Double-clicking resets zoom to the new full x and y ranges.
    const wrap = container.querySelector(".uplot-wrap");
    act(() => {
      wrap?.dispatchEvent(new MouseEvent("dblclick", { bubbles: true }));
    });
    expect(plot.scales.x).toEqual({ min: 0, max: 30 });
    expect(plot.scales.y.max).toBeGreaterThan(500);
  });

  it("recreates uPlot when series structure changes", () => {
    const base = makeDataset();
    act(() => {
      root?.render(
        <UPlotChart datasets={[base]} hidden={EMPTY_HIDDEN} timeLabel="Simulation Time / ps" />,
      );
    });

    expect(StubUPlot.instances).toHaveLength(1);

    const overlay = makeDataset({
      key: "overlay-mean",
      label: "Mean",
      color: "#161616",
      dash: "6 4",
      width: 2,
      endpoint: false,
    });
    act(() => {
      root?.render(
        <UPlotChart
          datasets={[base, overlay]}
          hidden={EMPTY_HIDDEN}
          timeLabel="Simulation Time / ps"
        />,
      );
    });

    expect(StubUPlot.instances).toHaveLength(2);
    expect(StubUPlot.instances[0].destroyed).toBe(true);
    expect(StubUPlot.instances[1].destroyed).toBe(false);
  });
});
