import { useEffect, useState, type ReactNode } from 'react';
import { useConnection } from '../hooks/useConnection';

const SEEN = 'maternasense_opened';
const MIN_MS = 900;
const MAX_MS = 4000;

function openedBefore(): boolean {
  try { return sessionStorage.getItem(SEEN) === '1'; } catch { return true; }
}

export function LoadingScreen({ message }: { message: string }) {
  return (
    <div className="boot" role="status">
      <svg viewBox="0 0 240 60" aria-hidden="true"><path pathLength={1} d="M0 32h58l8-10 8 10h20l8 16 12-42 12 38 7-12h20l8-8 8 8h71" /></svg>
      <strong>MaternaSense</strong>
      <p>{message}</p>
    </div>
  );
}

/** First entry per tab: wait for the first backend check, but never hold back the offline copy for long. */
export function WorkspaceGate({ children }: { children: ReactNode }) {
  const { lastCheckedAt } = useConnection();
  const [ready, setReady] = useState(openedBefore);
  const [minimumShown, setMinimumShown] = useState(false);

  useEffect(() => {
    if (ready) return;
    const min = window.setTimeout(() => setMinimumShown(true), MIN_MS);
    const max = window.setTimeout(() => setReady(true), MAX_MS);
    return () => { window.clearTimeout(min); window.clearTimeout(max); };
  }, [ready]);
  useEffect(() => { if (minimumShown && lastCheckedAt) setReady(true); }, [minimumShown, lastCheckedAt]);
  useEffect(() => {
    if (!ready) return;
    try { sessionStorage.setItem(SEEN, '1'); } catch { /* storage blocked: show it again next time */ }
  }, [ready]);

  if (ready) return <>{children}</>;
  return <LoadingScreen message={lastCheckedAt ? 'Opening the ward' : 'Connecting to the local system'} />;
}
