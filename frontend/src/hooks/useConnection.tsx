import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
} from "react";
import { api } from "../services/api";
import { idbGet } from "../services/db";
import {
  listOutbox,
  listSyntheticObservationQueue,
  type OutboxOp,
  type SyntheticObservationQueueRecord,
} from "../services/outbox";
import { syncOutbox, type SyncSummary } from "../services/sync";
import { getCachedData } from "../services/offlineCache";

interface ConnectionContextValue {
  browserOnline: boolean;
  apiReachable: boolean;
  shellAvailable: boolean;
  /** True only when both the browser reports a network AND the backend answered recently. */
  online: boolean;
  outbox: OutboxOp[];
  acknowledgedQueue: SyntheticObservationQueueRecord[];
  pendingQueue: OutboxOp[]; // pending/error ops awaiting sync
  reviewQueue: OutboxOp[]; // rejected/conflict ops needing human review
  queueReadError: string | null;
  syncing: boolean;
  lastSync: SyncSummary | null;
  offlineReadyAt: string | null;
  offlinePatients: number;
  lastCheckedAt: string | null;
  authRequired: boolean;
  checkHealth: () => Promise<boolean>;
  syncNow: (force?: boolean) => Promise<SyncSummary>;
  warmCache: () => Promise<void>;
  refreshQueue: () => void;
}

const noop = async () => ({
  at: "",
  applied: 0,
  duplicate: 0,
  conflict: 0,
  rejected: 0,
  failed: 0,
});
const ConnectionContext = createContext<ConnectionContextValue>({
  browserOnline: true,
  apiReachable: false,
  shellAvailable: false,
  online: false,
  outbox: [],
  acknowledgedQueue: [],
  pendingQueue: [],
  reviewQueue: [],
  syncing: false,
  queueReadError: null,
  lastSync: null,
  offlineReadyAt: null,
  offlinePatients: 0,
  lastCheckedAt: null,
  authRequired: false,
  checkHealth: async () => true,
  syncNow: noop,
  warmCache: async () => undefined,
  refreshQueue: () => undefined,
});

export function ConnectionProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  const [browserOnline, setBrowserOnline] = useState<boolean>(
    () => typeof navigator !== "undefined" && navigator.onLine,
  );
  const [apiReachable, setApiReachable] = useState<boolean>(false);
  const [shellAvailable, setShellAvailable] = useState<boolean>(
    !!navigator.serviceWorker?.controller,
  );
  const [outbox, setOutbox] = useState<OutboxOp[]>([]);
  const [acknowledgedQueue, setAcknowledgedQueue] = useState<
    SyntheticObservationQueueRecord[]
  >([]);
  const [queueReadError, setQueueReadError] = useState<string | null>(null);
  const [syncing, setSyncing] = useState(false);
  const [lastSync, setLastSync] = useState<SyncSummary | null>(null);
  const [lastCheckedAt, setLastCheckedAt] = useState<string | null>(null);
  const [offlineReadyAt, setOfflineReadyAt] = useState<string | null>(null);
  const [offlinePatients, setOfflinePatients] = useState(0);
  const [authRequired, setAuthRequired] = useState(false);
  const warming = useRef(false);

  const refreshQueue = useCallback(() => {
    void Promise.all([listOutbox(), listSyntheticObservationQueue()])
      .then(([operations, observations]) => {
        setOutbox(operations);
        setAcknowledgedQueue(
          observations.filter((row) => row.state === "acknowledged"),
        );
        setQueueReadError(null);
      })
      .catch(() =>
        setQueueReadError(
          "Unable to read the local synchronization queue. Existing records may still be pending.",
        ),
      );
  }, []);

  const refreshWarmMeta = useCallback(async () => {
    const m = await getCachedData<{ at: string; patients: number }>(
      "warm-meta",
    );
    setOfflineReadyAt(m?.data.at ?? null);
    setOfflinePatients(m?.data.patients ?? 0);
  }, []);

  const checkHealth = useCallback(async () => {
    try {
      await api.health();
      setApiReachable(true);
      setLastCheckedAt(new Date().toISOString());
      return true;
    } catch {
      setApiReachable(false);
      setLastCheckedAt(new Date().toISOString());
      return false;
    }
  }, []);

  const syncNow = useCallback(
    async (force = false) => {
      setSyncing(true);
      try {
        return await syncOutbox(force);
      } finally {
        setSyncing(false);
        refreshQueue();
      }
    },
    [refreshQueue],
  );

  const warmCache = useCallback(async () => {
    if (warming.current) return;
    warming.current = true;
    try {
      await api.warmOfflineCache();
      await refreshWarmMeta();
    } catch {
      /* offline or unauthorised: keep the previous copy */
    } finally {
      warming.current = false;
    }
  }, [refreshWarmMeta]);

  // When connectivity is (re)established: sync queued work first, then refresh the offline copy.
  const onBecameOnline = useCallback(async () => {
    const summary = await syncNow();
    if (!summary.networkError) await warmCache();
  }, [syncNow, warmCache]);

  useEffect(() => {
    refreshQueue();
    void refreshWarmMeta();
    void idbGet<SyncSummary>("meta", "last_sync").then(
      (s) => s && setLastSync(s),
    );
    const onOnline = () => {
      setBrowserOnline(true);
      void checkHealth().then((ok) => {
        if (ok) void onBecameOnline();
      });
    };
    const onOffline = () => {
      setBrowserOnline(false);
      void checkHealth();
    };
    const onApiOnline = () => setApiReachable(true);
    const onApiOffline = () => setApiReachable(false);
    const onSyncState = (e: Event) => {
      const d = (e as CustomEvent).detail as {
        syncing: boolean;
        summary?: SyncSummary;
      };
      setSyncing(d.syncing);
      if (d.summary) {
        setLastSync(d.summary);
        setAuthRequired(!!d.summary.authRequired);
      }
    };
    const onAuth = () => setAuthRequired(true);
    const onShellReady = () => setShellAvailable(true);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    window.addEventListener("maternasense:api-online", onApiOnline);
    window.addEventListener("maternasense:api-offline", onApiOffline);
    window.addEventListener("maternasense:outbox-changed", refreshQueue);
    window.addEventListener("maternasense:sync-state", onSyncState);
    window.addEventListener("maternasense:auth-required", onAuth);
    window.addEventListener("maternasense:sw-ready", onShellReady);

    void checkHealth().then((ok) => {
      if (ok) void onBecameOnline();
    });
    const timer = window.setInterval(() => {
      void checkHealth().then(async (ok) => {
        const now = Date.now();
        if (
          ok &&
          (await listOutbox().catch(() => [])).some(
            (o) =>
              (o.state === "pending" || o.state === "error") &&
              (!o.next_attempt_at ||
                !Number.isFinite(Date.parse(o.next_attempt_at)) ||
                Date.parse(o.next_attempt_at) <= now),
          )
        )
          await syncNow();
      });
    }, 20000);
    const warmTimer = window.setInterval(
      () => navigator.onLine && void warmCache(),
      5 * 60 * 1000,
    );
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
      window.removeEventListener("maternasense:api-online", onApiOnline);
      window.removeEventListener("maternasense:api-offline", onApiOffline);
      window.removeEventListener("maternasense:outbox-changed", refreshQueue);
      window.removeEventListener("maternasense:sync-state", onSyncState);
      window.removeEventListener("maternasense:auth-required", onAuth);
      window.removeEventListener("maternasense:sw-ready", onShellReady);
      window.clearInterval(timer);
      window.clearInterval(warmTimer);
    };
  }, [
    checkHealth,
    onBecameOnline,
    refreshQueue,
    refreshWarmMeta,
    syncNow,
    warmCache,
  ]);

  useEffect(() => {
    if (!browserOnline || !apiReachable) return;
    const retryTimes = outbox
      .filter((op) => op.state === "error" && op.next_attempt_at)
      .map((op) => Date.parse(op.next_attempt_at!))
      .filter(Number.isFinite);
    if (retryTimes.length === 0) return;
    const delay = Math.max(0, Math.min(...retryTimes) - Date.now());
    const timer = window.setTimeout(() => {
      void syncNow();
    }, delay);
    return () => window.clearTimeout(timer);
  }, [apiReachable, browserOnline, outbox, syncNow]);

  const pendingQueue = outbox.filter(
    (o) => o.state === "pending" || o.state === "error",
  );
  const reviewQueue = outbox.filter(
    (o) => o.state === "rejected" || o.state === "conflict",
  );

  return (
    <ConnectionContext.Provider
      value={{
        browserOnline,
        apiReachable,
        shellAvailable,
        online: browserOnline && apiReachable,
        outbox,
        acknowledgedQueue,
        pendingQueue,
        reviewQueue,
        queueReadError,
        syncing,
        lastSync,
        offlineReadyAt,
        offlinePatients,
        lastCheckedAt,
        authRequired,
        checkHealth,
        syncNow,
        warmCache,
        refreshQueue,
      }}
    >
      {children}
    </ConnectionContext.Provider>
  );
}

export function useConnection() {
  return useContext(ConnectionContext);
}
