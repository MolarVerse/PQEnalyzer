import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { useSession } from "./useSession";

(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true;

type Listener = () => void;

class StubEventSource {
  static last: StubEventSource | null = null;
  listeners = new Map<string, Listener[]>();
  constructor(public url: string) {
    StubEventSource.last = this;
  }
  addEventListener(type: string, listener: Listener) {
    this.listeners.set(type, [...(this.listeners.get(type) ?? []), listener]);
  }
  close() {}
  emit(type: string) {
    for (const listener of this.listeners.get(type) ?? []) listener();
  }
}

const files = [{ name: "md.en", label: "md.en", rows: 5, mtime: 1, changed: false }];
const meta = { reader: "Reader", time_label: "Time", files, stale: false };

function json(body: unknown) {
  return Promise.resolve(new Response(JSON.stringify(body), { status: 200 }));
}

let requests: string[] = [];
const loadingStates: boolean[] = [];
let latest: ReturnType<typeof useSession> | null = null;

function Probe() {
  latest = useSession();
  loadingStates.push(latest.loading);
  return null;
}

let container: HTMLDivElement;
let root: Root | null = null;

beforeEach(() => {
  requests = [];
  loadingStates.length = 0;
  vi.stubGlobal("EventSource", StubEventSource);
  vi.stubGlobal("fetch", vi.fn((input: string, init?: RequestInit) => {
    const url = String(input);
    requests.push(`${init?.method ?? "GET"} ${url}`);
    if (url.startsWith("/api/refresh")) {
      return json({
        files,
        stale: false,
        session: {
          meta,
          parameters: [{ name: "TEMPERATURE" }],
          summaries: [{ parameter: "TEMPERATURE", mean: 2 }],
        },
      });
    }
    if (url.startsWith("/api/meta")) return json(meta);
    if (url.startsWith("/api/parameters")) return json({ parameters: [] });
    if (url.startsWith("/api/summaries")) return json({ summaries: [] });
    return json({ files, stale: true });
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

it("refreshes a stale session in one request without unmounting charts", async () => {
  await act(async () => {
    root?.render(<Probe />);
  });
  await act(async () => {
    await Promise.resolve();
  });
  const generation = latest?.generation ?? 0;
  requests = [];
  loadingStates.length = 0;

  await act(async () => {
    StubEventSource.last?.emit("stale");
    await new Promise((resolve) => setTimeout(resolve, 0));
  });

  expect(requests).toEqual(["POST /api/refresh?session=true"]);
  expect(loadingStates).not.toContain(true);
  expect(latest?.parameters).toEqual([{ name: "TEMPERATURE" }]);
  expect(latest?.generation).toBe(generation + 1);
});
