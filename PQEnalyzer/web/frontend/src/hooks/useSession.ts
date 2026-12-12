import { useCallback, useEffect, useRef, useState } from "react";
import {
  fetchMeta,
  fetchParameters,
  fetchStatus,
  fetchSummaries,
  postRefresh,
  type Meta,
  type Parameter,
  type SummaryEntry,
  type FileView,
  ALL_FILES,
} from "../api";
import { useLiveStatus } from "./useLiveStatus";

/**
 * Session-level data: files, parameters, and dashboard summaries, kept
 * fresh by live staleness pushes (status poll only where SSE is
 * unavailable). Parameter-level data lives in useParameterData; the
 * generation counter tells parameter charts when a refresh reloaded the
 * session so they can fetch their current data too.
 */
export function useSession(view: FileView = ALL_FILES) {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [parameters, setParameters] = useState<Parameter[]>([]);
  const [summaries, setSummaries] = useState<SummaryEntry[]>([]);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [updatedAt, setUpdatedAt] = useState<string | null>(null);
  const [generation, setGeneration] = useState(0);
  const viewRef = useRef(view);
  viewRef.current = view;
  const excludeKey = view.exclude.join(",");
  const autoRefreshRef = useRef(autoRefresh);
  autoRefreshRef.current = autoRefresh;

  const loadSession = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [loadedMeta, loadedParams, loadedSummaries] = await Promise.all([
        fetchMeta(),
        fetchParameters(),
        fetchSummaries(viewRef.current),
      ]);
      setMeta(loadedMeta);
      setParameters(loadedParams);
      setSummaries(loadedSummaries);
      setUpdatedAt(new Date().toLocaleTimeString());
      setGeneration((value) => value + 1);
    } catch (error) {
      setError(error instanceof Error ? error.message : String(error));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSession();
  }, [loadSession]);

  // Hiding or showing files changes the dashboard numbers.
  const firstExclude = useRef(true);
  useEffect(() => {
    if (firstExclude.current) {
      firstExclude.current = false;
      return;
    }
    let active = true;
    fetchSummaries(viewRef.current)
      .then((loaded) => { if (active) setSummaries(loaded); })
      .catch(() => { if (active) setSummaries([]); });
    return () => { active = false; };
  }, [excludeKey]);

  // Charts stay mounted (and keep their zoom) while new data comes in.
  const refreshNow = useCallback(async () => {
    try {
      const fresh = await postRefresh(viewRef.current);
      if (!fresh.session) {
        await loadSession();
        return;
      }
      setMeta(fresh.session.meta);
      setParameters(fresh.session.parameters);
      setSummaries(fresh.session.summaries);
      setError(null);
      setUpdatedAt(new Date().toLocaleTimeString());
      setGeneration((value) => value + 1);
    } catch {
      /* transient failure: keep showing last good data */
    }
  }, [loadSession]);

  // Push-driven freshness: on a stale event (or a reconnect, which may
  // have missed pushes) sync file rows once, then auto-refresh when on.
  const syncFromStatus = useCallback(async () => {
    try {
      const status = await fetchStatus();
      setMeta((current) =>
        current ? { ...current, files: status.files, stale: status.stale } : current,
      );
      if (status.stale && autoRefreshRef.current) {
        await refreshNow();
      }
    } catch {
      /* transient failure: keep showing last good data */
    }
  }, [refreshNow]);

  // A stale push already says the files changed: refresh straight away.
  const onStale = useCallback(() => {
    if (autoRefreshRef.current) void refreshNow();
    else void syncFromStatus();
  }, [refreshNow, syncFromStatus]);

  const connection = useLiveStatus({
    onStale,
    onReconnect: () => void syncFromStatus(),
  });

  // Resuming auto-refresh must pick up staleness reported while paused
  // (pushes only fire on transitions, so no new event is coming).
  const stale = meta?.stale ?? false;
  useEffect(() => {
    if (autoRefresh && stale) void syncFromStatus();
  }, [autoRefresh, stale, syncFromStatus]);

  return {
    meta,
    parameters,
    summaries,
    autoRefresh,
    setAutoRefresh,
    loading,
    error,
    updatedAt,
    generation,
    connection,
    fileCount: meta?.files.length ?? 0,
    loadSession,
    refreshNow,
  };
}
