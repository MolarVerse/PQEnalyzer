import { describe, expect, it } from "vitest";
import { excludedIndices, fileSummary, naturalCompare } from "./fileView";

const file = (path: string) => ({ label: path, path, rows: 1, stale: false });

describe("file view helpers", () => {
  it("sorts numbered files naturally", () => {
    expect(["run-10.en", "run-2.en", "run-1.en"].sort(naturalCompare)).toEqual([
      "run-1.en", "run-2.en", "run-10.en",
    ]);
  });

  it("maps hidden paths to file indices", () => {
    const files = [file("/a.en"), file("/b.en"), file("/c.en")];
    expect(excludedIndices(files, new Set(["/c.en", "/a.en", "/gone.en"]))).toEqual([0, 2]);
  });

  it("names how many files are shown", () => {
    expect(fileSummary(60, 0)).toBe("Files: 60 shown");
    expect(fileSummary(60, 55)).toBe("Files: 5 of 60 shown");
  });
});
