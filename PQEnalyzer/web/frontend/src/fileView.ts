import type { FileStatus } from "./api";

/** Sort run-2 before run-10. */
export function naturalCompare(a: string, b: string): number {
  return a.localeCompare(b, undefined, { numeric: true, sensitivity: "base" });
}

/** Indices of loaded files whose path the user hid. */
export function excludedIndices(files: FileStatus[], hidden: Set<string>): number[] {
  return files.flatMap((file, index) => (hidden.has(file.path) ? [index] : []));
}

/** Toolbar label, e.g. "Files: 5 of 60 shown". */
export function fileSummary(total: number, hiddenCount: number): string {
  return hiddenCount ? `Files: ${total - hiddenCount} of ${total} shown` : `Files: ${total} shown`;
}
