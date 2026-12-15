import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true;

vi.mock("@molarverse/pq-design", () => ({
  useResolvedScheme: () => "light",
}));

import { DashboardView } from "./DashboardView";

describe("DashboardView", () => {
  let host: HTMLDivElement;
  let root: Root;

  beforeEach(() => {
    host = document.createElement("div");
    document.body.append(host);
    root = createRoot(host);
  });

  afterEach(() => {
    act(() => root.unmount());
    host.remove();
  });

  it("shows one hint instead of an empty grid when no parameters are found", () => {
    act(() => {
      root.render(
        <DashboardView
          summaries={[]}
          fileCount={2}
          mode="series"
          sortMode="name"
          onSortMode={() => undefined}
          onInspect={() => undefined}
          viewSwitch={null}
        />,
      );
    });
    expect(host.querySelector(".spark-grid")).toBeNull();
    expect(host.querySelectorAll(".output-empty")).toHaveLength(1);
    expect(host.textContent).toContain(".info file");
  });
});
