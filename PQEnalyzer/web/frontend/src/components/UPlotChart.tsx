/*
 * uPlot time chart for PQEnalyzer Web.
 * uPlot draws lines, axes, grid, and the brush selection on canvas; React
 * owns everything annotation-like (legend, tooltip, dots, MSER marker,
 * presets) so the flat-mono language stays in one place. Nulls stay gaps
 * (spanGaps off); heterogeneous file grids are union-aligned, never
 * resampled.
 */

import {
  useEffect,
  useImperativeHandle,
  useMemo,
  useRef,
  useState,
  type Ref,
  type TouchEvent,
} from "react";
import uPlot, { type AlignedData } from "uplot";
import "uplot/dist/uPlot.min.css";
import { formatTick, formatValue } from "../api";
import { pinchRange, type TimeRange } from "../scale";
import { alignSeries } from "../chartData";
import { inspectIndex } from "../chartNavigation";
import { niceTicks, segmentLabel, type LineDataset } from "../charts";
import { useChartSize } from "../hooks/useChartSize";
import { chartPNG } from "./chartExport";
import { useChartTheme } from "../chartTheme";

const MONO_FONT = '11px "IBM Plex Mono", "JetBrains Mono", ui-monospace, monospace';

/** Hex #rrggbb with an alpha channel (raw series recede under overlays). */
function withAlpha(hex: string, alpha: number): string {
  const match = /^#([0-9a-f]{6})$/i.exec(hex);
  if (!match) return hex;
  const int = parseInt(match[1], 16);
  return `rgba(${(int >> 16) & 255},${(int >> 8) & 255},${int & 255},${alpha})`;
}

/** Above this many points a raw trace overdraws into a band. */
const DENSE_POINTS = 1500;

function isDense(dataset: LineDataset): boolean {
  return !dataset.key.startsWith("overlay-") && dataset.values.length > DENSE_POINTS;
}

/** True when a series has only one finite value or one distinct x value. */
function isSinglePoint(dataset: LineDataset): boolean {
  let finiteValues = 0;
  for (const value of dataset.values) {
    if (typeof value === "number") {
      finiteValues += 1;
      if (finiteValues > 1) break;
    }
  }
  if (finiteValues === 1) return true;
  const times = new Set<number>();
  for (const time of dataset.time) {
    if (typeof time === "number") {
      times.add(time);
      if (times.size > 1) return false;
    }
  }
  return times.size === 1;
}

export interface UPlotChartHandle {
  /** PNG data URL with plotted annotations and legend. */
  exportPNG: () => string | null;
}

export interface UPlotChartProps {
  datasets: LineDataset[];
  hidden: Set<string>;
  timeLabel: string;
  /** Keep discrete lag steps on integer tick marks. */
  integerX?: boolean;
  ariaLabel?: string;
  /** Reset zoom when the focused parameter changes, not on overlay changes. */
  resetKey?: string;
  height?: number;
  /** Provenance line for the footer, including the plotted point count. */
  caption?: string;
  /** Vertical event markers (e.g. the MSER truncation estimate). */
  markers?: { value: number; label: string }[];
  /** Hide time-range presets for lag views. */
  hideFooter?: boolean;
  ref?: Ref<UPlotChartHandle>;
}

/** Grafana-style quick ranges anchored on the longest given series. */
export function presetRangeFor(
  datasets: LineDataset[],
  points: number,
): TimeRange | null {
  const longest = datasets.reduce<LineDataset | null>(
    (best, dataset) =>
      !best || dataset.time.length > best.time.length ? dataset : best,
    null,
  );
  if (!longest) return null;
  const finite = longest.time.filter(
    (t): t is number => typeof t === "number",
  );
  if (finite.length < 2) return null;
  const end = finite[finite.length - 1];
  const start = finite[Math.max(0, finite.length - points)];
  return start < end ? { t0: start, t1: end } : null;
}

export function UPlotChart({
  datasets,
  hidden,
  timeLabel,
  integerX = false,
  ariaLabel = "Time series chart. Drag to zoom, double-click to reset.",
  resetKey,
  height = 380,
  caption,
  markers = [],
  hideFooter = false,
  ref,
}: UPlotChartProps) {
  const theme = useChartTheme();
  const { setElement: setWrapEl, size } = useChartSize(height);
  const [mountEl, setMountEl] = useState<HTMLDivElement | null>(null);
  const [plot, setPlot] = useState<uPlot | null>(null);
  const [, setPlotTick] = useState(0);
  const [zoom, setZoom] = useState<TimeRange | null>(null);
  const [cursorIdx, setCursorIdx] = useState<number | null>(null);
  const [selecting, setSelecting] = useState(false);
  const plotRef = useRef<uPlot | null>(null);
  const lastDataRef = useRef<AlignedData | null>(null);
  const lastHiddenRef = useRef(hidden);
  const lastZoomRef = useRef<TimeRange | null>(zoom);
  const pinchRef = useRef<{
    startDist: number;
    center: number;
    range: TimeRange;
  } | null>(null);

  const visible = useMemo(
    () => datasets.filter((dataset) => !hidden.has(dataset.key)),
    [datasets, hidden],
  );

  // Focus mode (TensorBoard-style): when derived overlays are on screen,
  // raw series recede so the derived lines lead. Endpoints stay bright.
  const dimmed = useMemo(
    () => visible.some((dataset) => dataset.key.startsWith("overlay-")),
    [visible],
  );

  const aligned = useMemo(
    () => alignSeries(datasets.map((d) => ({ time: d.time, values: d.values }))),
    [datasets],
  );

  // A new parameter resets zoom. Updating an overlay preserves the user's
  // selected range; y still spans the full visible data.
  useEffect(() => {
    setZoom(null);
    setCursorIdx(null);
  }, [resetKey]);

  const yRange = useMemo(() => {
    let v0 = Infinity;
    let v1 = -Infinity;
    visible.forEach((dataset) => {
      const count = Math.min(dataset.time.length, dataset.values.length);
      for (let i = 0; i < count; i += 1) {
        const v = dataset.values[i];
        if (typeof v !== "number" || !Number.isFinite(v)) continue;
        if (v < v0) v0 = v;
        if (v > v1) v1 = v;
      }
    });
    if (!Number.isFinite(v0)) return null;
    let range: [number, number];
    if (v0 === v1) {
      const pad = Math.abs(v0) * 0.05 || 0.5;
      range = [v0 - pad, v1 + pad];
    } else {
      const pad = (v1 - v0) * 0.06;
      range = [v0 - pad, v1 + pad];
    }
    return range;
  }, [visible]);

  const xFull: [number, number] | null = useMemo(
    () =>
      aligned.x.length > 1
        ? [aligned.x[0], aligned.x[aligned.x.length - 1]]
        : aligned.x.length === 1
          ? [aligned.x[0] - 0.5, aligned.x[0] + 0.5]
          : null,
    [aligned],
  );

  const data = useMemo(
    () => [aligned.x, ...aligned.columns] as AlignedData,
    [aligned],
  );

  // Changes only when uPlot options or series structure change, not on data refreshes.
  const structureKey = useMemo(
    () =>
      JSON.stringify([
        dimmed,
        timeLabel,
        integerX,
        datasets.map((dataset) => [
          dataset.key,
          dataset.color,
          dataset.width,
          dataset.dash ?? "",
          isSinglePoint(dataset),
          isDense(dataset),
        ]),
      ]),
    [datasets, dimmed, timeLabel, integerX],
  );

  const hasRange = xFull !== null && yRange !== null;
  const dataRef = useRef(data);
  dataRef.current = data;
  const datasetsRef = useRef(datasets);
  datasetsRef.current = datasets;
  const hiddenRef = useRef(hidden);
  hiddenRef.current = hidden;
  const xFullRef = useRef(xFull);
  xFullRef.current = xFull;
  const yRangeRef = useRef(yRange);
  yRangeRef.current = yRange;
  const zoomRef = useRef(zoom);
  zoomRef.current = zoom;

  const inspectableIndices = useMemo(
    () => aligned.x.flatMap((time, index) =>
      Number.isFinite(time) && datasets.some((dataset, datasetIndex) =>
        !hidden.has(dataset.key) && typeof aligned.columns[datasetIndex]?.[index] === "number"
      ) ? [index] : []),
    [aligned, datasets, hidden],
  );

  useImperativeHandle(
    ref,
    () => ({
      exportPNG: () => {
        const canvas = mountEl?.querySelector("canvas");
        if (!canvas) return null;
        if (!plot) return null;
        const endpoints = visible
          .filter((dataset) => dataset.endpoint)
          .map((dataset) => {
            for (let i = Math.min(dataset.time.length, dataset.values.length) - 1; i >= 0; i -= 1) {
              const t = dataset.time[i];
              const v = dataset.values[i];
              if (typeof t === "number" && typeof v === "number") return { t, v, color: dataset.color };
            }
            return null;
          })
          .filter((point) => point !== null);
        return chartPNG({ source: canvas, plot, visible, markers, endpoints, caption, theme });
      },
    }),
    [mountEl, plot, visible, markers, caption, theme],
  );

  useEffect(() => {
    if (!mountEl || !hasRange || size.w <= 0) return;
    const currentDatasets = datasetsRef.current;
    const initialData = dataRef.current;
    const opts: uPlot.Options = {
      width: size.w,
      height: size.h,
      legend: { show: false },
      cursor: {
        show: true,
        x: true,
        y: false,
        drag: { setScale: false, x: true, y: false },
        points: { show: false },
      },
      select: { show: true, left: 0, top: 0, width: 0, height: 0 },
      scales: {
        // Function ranges so setScale and setData updates never snap back to creation bounds.
        x: {
          time: false,
          range: (_u, min, max) => [
            min ?? xFullRef.current?.[0] ?? 0,
            max ?? xFullRef.current?.[1] ?? 1,
          ],
        },
        y: {
          range: (_u, min, max) => [
            min ?? yRangeRef.current?.[0] ?? 0,
            max ?? yRangeRef.current?.[1] ?? 1,
          ],
        },
      },
      axes: [
        {
          stroke: theme.inkSoft,
          grid: { show: false },
          ticks: { show: true, size: 5, width: 1, stroke: theme.tick },
          font: MONO_FONT,
          splits: integerX ? (_u, _axis, min, max, foundIncr) => {
            const step = Math.max(1, Math.ceil(foundIncr || (max - min) / 8));
            const ticks: number[] = [];
            for (let value = Math.ceil(min / step) * step; value <= max; value += step) {
              ticks.push(value);
            }
            return ticks;
          } : (_u, _axis, min, max) => niceTicks(
            min, max, Math.max(2, Math.min(9, Math.floor(size.w / 100))),
          ),
          values: (_u, vals) => vals.map((v) => formatTick(v)),
          label: timeLabel,
          labelSize: 14,
          labelFont: MONO_FONT,
        },
        {
          stroke: theme.inkSoft,
          grid: { show: true, stroke: theme.grid, width: 1 },
          ticks: { show: true, size: 5, width: 1, stroke: theme.tick },
          font: MONO_FONT,
          size: 58,
          splits: (_u, _axis, min, max) => niceTicks(
            min, max, Math.max(3, Math.min(6, Math.floor(size.h / 170))),
          ),
          values: (_u, vals) => vals.map((v) => formatTick(v)),
        },
      ],
      series: [
        {},
        ...currentDatasets.map((dataset) => {
          const isOverlay = dataset.key.startsWith("overlay-");
          const dense = isDense(dataset);
          return {
            label: dataset.label,
            stroke:
              dimmed && !isOverlay
                ? withAlpha(dataset.color, 0.75)
                : dense
                  ? withAlpha(dataset.color, 0.85)
                  : dataset.color,
            width: dense ? 1 : dataset.width,
            dash: dataset.dash
              ? dataset.dash.split(" ").map(Number)
              : undefined,
            spanGaps: false,
            points: {
              show: isSinglePoint(dataset),
            },
          };
        }),
      ],
      hooks: {
        setSelect: [
          (u) => {
            const sel = u.select;
            if (Math.abs(sel.width) < 8) return;
            const t0 = u.posToVal(sel.left, "x");
            const t1 = u.posToVal(sel.left + sel.width, "x");
            if (t1 > t0) setZoom({ t0, t1 });
            u.setSelect({ left: 0, top: 0, width: 0, height: 0 }, false);
          },
        ],
        setCursor: [(u) => {
          const index = u.cursor.idx ?? null;
          // Rebuilding the plot must preserve a keyboard-selected point.
          if (index !== null || document.activeElement !== mountEl.parentElement) {
            setCursorIdx(index);
          }
        }],
      },
    };
    const next = new uPlot(opts, initialData, mountEl);
    currentDatasets.forEach((dataset, index) => {
      if (hiddenRef.current.has(dataset.key)) next.setSeries(index + 1, { show: false });
    });
    const initialX = zoomRef.current ?? (xFullRef.current ? { t0: xFullRef.current[0], t1: xFullRef.current[1] } : null);
    if (initialX) next.setScale("x", { min: initialX.t0, max: initialX.t1 });
    if (yRangeRef.current) next.setScale("y", { min: yRangeRef.current[0], max: yRangeRef.current[1] });
    plotRef.current = next;
    lastDataRef.current = initialData;
    setPlot(next);
    return () => {
      plotRef.current = null;
      lastDataRef.current = null;
      setPlot(null);
      next.destroy();
    };
  }, [mountEl, size.w, size.h, structureKey, hasRange, theme]);

  // Update data in place when structure is unchanged; keep zoomed scales untouched.
  useEffect(() => {
    const current = plotRef.current;
    if (!current || lastDataRef.current === data) return;
    lastDataRef.current = data;
    current.setData(data, false);
    if (!zoomRef.current) {
      if (xFullRef.current) current.setScale("x", { min: xFullRef.current[0], max: xFullRef.current[1] });
      if (yRangeRef.current) current.setScale("y", { min: yRangeRef.current[0], max: yRangeRef.current[1] });
    }
    setPlotTick((tick) => tick + 1);
  }, [data]);

  // Legend toggles ride setSeries (no rebuild, zoom preserved); y follows visible data.
  useEffect(() => {
    if (lastHiddenRef.current === hidden) return;
    lastHiddenRef.current = hidden;
    const current = plotRef.current;
    if (!current) return;
    datasetsRef.current.forEach((dataset, index) => {
      current.setSeries(index + 1, { show: !hidden.has(dataset.key) });
    });
    if (yRangeRef.current) {
      current.setScale("y", { min: yRangeRef.current[0], max: yRangeRef.current[1] });
    }
    setPlotTick((tick) => tick + 1);
  }, [hidden]);

  useEffect(() => {
    if (lastZoomRef.current === zoom) return;
    lastZoomRef.current = zoom;
    const current = plotRef.current;
    if (!current) return;
    if (zoom) {
      current.setScale("x", { min: zoom.t0, max: zoom.t1 });
    } else {
      if (xFullRef.current) current.setScale("x", { min: xFullRef.current[0], max: xFullRef.current[1] });
      if (yRangeRef.current) current.setScale("y", { min: yRangeRef.current[0], max: yRangeRef.current[1] });
    }
    setPlotTick((tick) => tick + 1);
  }, [zoom]);

  /** Grafana-style quick ranges anchored on the longest visible series. */
  const presetRange = (points: number): TimeRange | null =>
    presetRangeFor(visible, points);

  const isPresetActive = (points: number | null): boolean => {
    if (points === null) return zoom === null;
    if (!zoom) return false;
    const range = presetRange(points);
    return (
      range !== null &&
      Math.abs(range.t0 - Math.min(zoom.t0, zoom.t1)) < 1e-9 &&
      Math.abs(range.t1 - Math.max(zoom.t0, zoom.t1)) < 1e-9
    );
  };

  if (!visible.length) {
    return (
      <div className="chart-empty" style={{ height }}>
        All series hidden — toggle the legend to show them.
      </div>
    );
  }
  if (!xFull || !yRange) {
    return (
      <div className="chart-empty" style={{ height }}>
        No finite values to plot.
      </div>
    );
  }

  // uPlot exposes bbox in device pixels, while valToPos() and our HTML
  // annotations use CSS pixels. Mixing them shifts dots and markers on
  // high-density displays.
  const bbox = plot ? {
    left: plot.bbox.left / uPlot.pxRatio,
    top: plot.bbox.top / uPlot.pxRatio,
    height: plot.bbox.height / uPlot.pxRatio,
  } : null;
  const scaleX = plot ? { min: plot.scales.x.min!, max: plot.scales.x.max! } : null;
  const inView = (t: number) =>
    scaleX !== null && t >= scaleX.min && t <= scaleX.max;

  const hoverRows =
    cursorIdx !== null && !selecting && pinchRef.current === null && bbox && plot
      ? datasets
          .map((dataset, index) => {
            if (hidden.has(dataset.key)) return null;
            const value = aligned.columns[index]?.[cursorIdx];
            if (typeof value !== "number") return null;
            return {
              key: dataset.key,
              label: segmentLabel(dataset.segments, aligned.x[cursorIdx]) ?? dataset.label,
              color: dataset.color,
              time: aligned.x[cursorIdx],
              value,
            };
          })
          .filter((row) => row !== null)
      : [];

  const hoverX =
    hoverRows.length && bbox && plot
      ? bbox.left + plot.valToPos(hoverRows[0].time, "x")
      : 0;
  const tooltipLeft = Math.max(8, Math.min(hoverX + 12, size.w - 230));

  const endpoints = visible
    .filter((dataset) => dataset.endpoint)
    .map((dataset) => {
      const count = Math.min(dataset.time.length, dataset.values.length);
      for (let i = count - 1; i >= 0; i -= 1) {
        const t = dataset.time[i];
        const v = dataset.values[i];
        if (typeof t === "number" && typeof v === "number") {
          return { key: dataset.key, color: dataset.color, t, v };
        }
      }
      return null;
    })
    .filter(
      (point): point is { key: string; color: string; t: number; v: number } =>
        point !== null,
    );

  const onTouchStart = (event: TouchEvent<HTMLDivElement>) => {
    if (event.touches.length !== 2 || !plot) return;
    const first = event.touches[0];
    const second = event.touches[1];
    const rect = event.currentTarget.getBoundingClientRect();
    const centerPx =
      (first.clientX + second.clientX) / 2 - rect.left - plot.bbox.left / uPlot.pxRatio;
    const scales = plot.scales.x;
    if (scales.min == null || scales.max == null) return;
    pinchRef.current = {
      startDist: Math.hypot(
        first.clientX - second.clientX,
        first.clientY - second.clientY,
      ),
      center: plot.posToVal(centerPx, "x"),
      range: { t0: scales.min, t1: scales.max },
    };
    setCursorIdx(null);
  };

  const onTouchMove = (event: TouchEvent<HTMLDivElement>) => {
    const pinch = pinchRef.current;
    if (!pinch || event.touches.length !== 2) return;
    const first = event.touches[0];
    const second = event.touches[1];
    const dist = Math.hypot(
      first.clientX - second.clientX,
      first.clientY - second.clientY,
    );
    if (dist <= 0) return;
    setZoom(pinchRange(pinch.range, pinch.center, pinch.startDist / dist));
  };

  const onTouchEnd = (event: TouchEvent<HTMLDivElement>) => {
    if (event.touches.length < 2) pinchRef.current = null;
  };

  return (
    <>
      <div
        className="chart-wrap uplot-wrap"
        ref={setWrapEl}
        data-zoom={zoom ? `${zoom.t0.toFixed(0)}-${zoom.t1.toFixed(0)}` : "all"}
        role="group"
        tabIndex={0}
        aria-label={`${ariaLabel} Use left and right arrow keys to inspect values; Home and End jump to the first and last point.`}
        onKeyDown={(event) => {
          if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
          event.preventDefault();
          setCursorIdx(inspectIndex(inspectableIndices, cursorIdx, event.key));
        }}
        onMouseDown={(event) => {
          if (event.button === 0) setSelecting(true);
        }}
        onMouseUp={() => setSelecting(false)}
        onMouseLeave={(event) => {
          setSelecting(false);
          if (document.activeElement !== event.currentTarget) setCursorIdx(null);
        }}
        onDoubleClick={() => setZoom(null)}
        onTouchStart={onTouchStart}
        onTouchMove={onTouchMove}
        onTouchEnd={onTouchEnd}
        onTouchCancel={onTouchEnd}
      >
        {xFull && yRange && (
          <div
            ref={setMountEl}
            className="uplot-mount"
            style={{ width: size.w, height: size.h }}
          />
        )}
        {bbox && plot && (
          <div className="uplot-overlays" aria-hidden="true">
            {markers
              .filter((marker) => inView(marker.value))
              .map((marker, markerIndex) => (
                <div key={`${marker.value}-${markerIndex}`}>
                  <div
                    className="uplot-marker"
                    style={{
                      left: bbox.left + plot.valToPos(marker.value, "x"),
                      top: bbox.top,
                      height: bbox.height,
                    }}
                  />
                  <span
                    className="uplot-marker-label"
                    style={{
                      left: bbox.left + plot.valToPos(marker.value, "x") + 4,
                      top: bbox.top + 12 + (markerIndex % 2) * 14,
                    }}
                  >
                    {marker.label}
                  </span>
                </div>
              ))}
            {endpoints
              .filter((point) => inView(point.t))
              .map((point) => (
                <div
                  key={`end-${point.key}`}
                  className="uplot-dot"
                  style={{
                    left: bbox.left + plot.valToPos(point.t, "x"),
                    top: bbox.top + plot.valToPos(point.v, "y"),
                    background: point.color,
                  }}
                />
              ))}
            {hoverRows.map((row) => (
              <div
                key={row.key}
                className="uplot-dot uplot-hover-dot"
                style={{
                  left: bbox.left + plot.valToPos(row.time, "x"),
                  top: bbox.top + plot.valToPos(row.value, "y"),
                  borderColor: row.color,
                }}
              />
            ))}
            {hoverRows.length > 0 && (
              <div
                className="uplot-vline"
                style={{
                  left: hoverX,
                  top: bbox.top,
                  height: bbox.height,
                }}
              />
            )}
          </div>
        )}
        {hoverRows.length > 0 && (
          <div className="chart-tooltip" aria-hidden="true" style={{ left: tooltipLeft, top: 8 }}>
            <strong>{formatTick(hoverRows[0].time)}</strong>
            <table>
              <tbody>
                {[...hoverRows]
                  .sort((a, b) => b.value - a.value)
                  .map((row) => (
                    <tr key={row.key}>
                      <td>
                        <i style={{ background: row.color }} />
                        {row.label}
                      </td>
                      <td>{formatValue(row.value)}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        )}
        <span className="visually-hidden" aria-live="polite">
          {hoverRows.length > 0
            ? `${timeLabel} ${formatTick(hoverRows[0].time)}. ${hoverRows.map((row) => `${row.label} ${formatValue(row.value)}`).join(". ")}`
            : ""}
        </span>
      </div>
      {!hideFooter && (
        <div className="chart-foot">
          {datasets.some((dataset) => dataset.time.length > 1000) && (
            <span className="chart-presets" role="group" aria-label="Range">
            {PRESETS.filter((preset) => preset.points === null || datasets.some((dataset) => dataset.time.length > preset.points!)).map((preset) => {
              const active = isPresetActive(preset.points);
              return (
                <button
                  key={preset.label}
                  type="button"
                  className={`chart-foot-action${active ? " active" : ""}`}
                  aria-pressed={active}
                  onClick={() => {
                    if (preset.points === null) setZoom(null);
                    else {
                      const range = presetRange(preset.points);
                      if (range) setZoom(range);
                    }
                  }}
                >
                  {preset.label}
                </button>
              );
            })}
            </span>
          )}
          {caption && <span>{caption}</span>}
        </div>
      )}
    </>
  );
}

export const PRESETS: { label: string; points: number | null }[] = [
  { label: "All", points: null },
  { label: "Last 5k", points: 5000 },
  { label: "Last 1k", points: 1000 },
];
