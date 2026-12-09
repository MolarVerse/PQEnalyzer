import { Toggle } from "@molarverse/pq-design";
import type { FileStatus } from "../api";
import { naturalCompare } from "../fileView";

export function FilesPanel({
  files,
  hidden,
  setHidden,
  split,
  setSplit,
  onClose,
}: {
  files: FileStatus[];
  hidden: Set<string>;
  setHidden: (next: Set<string>) => void;
  split: boolean;
  setSplit: (value: boolean) => void;
  onClose: () => void;
}) {
  const ordered = [...files].sort((a, b) => naturalCompare(a.label, b.label));
  const toggle = (path: string, shown: boolean) => {
    const next = new Set(hidden);
    if (shown) next.delete(path);
    else next.add(path);
    setHidden(next);
  };
  return (
    <section id="file-list" className="tools-panel" role="dialog" aria-label="Files">
      <div className="tools-head">
        <strong>Files</strong>
        <div className="tools-head-actions">
          <button type="button" className="ghost-action" aria-label="Close files" title="Close (Esc)" onClick={onClose}>
            <span aria-hidden="true">×</span>
          </button>
        </div>
      </div>
      <section className="setup-section">
        <div className="toggle-group">
          <Toggle label="Show files separately" checked={split} onChange={setSplit} />
        </div>
        <div className="file-list-actions">
          <button type="button" className="ghost-action" onClick={() => setHidden(new Set())}>Show all</button>
          <button type="button" className="ghost-action" onClick={() => setHidden(new Set(files.map((file) => file.path)))}>Hide all</button>
        </div>
        <div className="toggle-group file-list">
          {ordered.map((file) => (
            <Toggle
              key={file.path}
              label={file.label}
              checked={!hidden.has(file.path)}
              onChange={(shown) => toggle(file.path, shown)}
            />
          ))}
        </div>
      </section>
    </section>
  );
}
