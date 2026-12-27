import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import {
  Activity, AlertTriangle, ClipboardCheck, CircleHelp, LayoutDashboard, Menu, Moon, RefreshCw,
  Settings, ShieldAlert, Sun, Users, WifiOff, Wifi, X, DownloadCloud, KeyRound, LifeBuoy,
} from 'lucide-react';
import { useConnection } from '../hooks/useConnection';
import { probeStorage } from '../services/db';
import { useTheme } from '../hooks/useTheme';
import { formatDateTime } from '../utils/formatters';
import { deriveConnectionState } from '../utils/connectionStatus';
import { getOperator } from '../services/appSettings';
import { getLanguage, setLanguage, t, type InterfaceLanguage } from '../utils/i18n';

const NAV_ITEMS = [
  { to: '/', label: 'Labour Dashboard', icon: LayoutDashboard, exact: true, group: 'Workspace' },
  { to: '/patients', label: 'Patient Records', icon: Users, group: 'Workspace' },
  { to: '/labour-care-guide', label: 'Labour Care Guide', icon: ClipboardCheck, group: 'Workspace' },
  { to: '/alerts', label: 'Alerts & Escalations', icon: AlertTriangle, group: 'Workspace' },
  { to: '/tasks', label: 'Follow-up Tasks', icon: ClipboardCheck, group: 'Workspace' },
  { to: '/handover', label: 'Shift Reports', icon: ClipboardCheck, group: 'Workspace' },
  { to: '/signals', label: 'Signal Analysis', icon: Activity, group: 'Tools' },
  { to: '/ctg-research', label: 'CTG Research', icon: Activity, group: 'Tools' },
  { to: '/settings', label: 'Settings', icon: Settings, group: 'Tools' },
];

function navLabel(to: string, language: InterfaceLanguage): string {
  if (to === '/') return t('dashboard', language);
  if (to === '/patients') return t('patients', language);
  if (to === '/labour-care-guide') return t('labourCareGuide', language);
  if (to === '/alerts') return t('alerts', language);
  if (to === '/tasks') return 'Follow-up Tasks';
  if (to === '/handover') return t('handover', language);
  if (to === '/signals') return t('signals', language);
  if (to === '/ctg-research') return t('ctgResearch', language);
  if (to === '/settings') return t('settings', language);
  return 'Workspace';
}

const TITLES: Array<[RegExp, string]> = [
  [/^\/$/, 'Labour Dashboard'],
  [/^\/patients\/.+/, 'Patient workspace'],
  [/^\/patients$/, 'Patient Records'],
  [/^\/labour-care-guide/, 'Labour Care Guide'],
  [/^\/alerts/, 'Alerts & Escalations'],
  [/^\/tasks/, 'Follow-up Tasks'],
  [/^\/handover/, 'Shift Reports'],
  [/^\/signals/, 'Signal analysis'],
  [/^\/ctg-research/, 'CTG research'],
  [/^\/settings/, 'Settings'],
];

export function AppLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { theme, toggleTheme } = useTheme();
  const [storageProblem, setStorageProblem] = useState<string | null>(null);
  const [helpOpen, setHelpOpen] = useState(false);
  const [now, setNow] = useState(() => new Date());
  const [operatorName, setOperatorName] = useState(() => getOperator());
  const [language, setLanguageState] = useState<InterfaceLanguage>(() => getLanguage());
  useEffect(() => {
    let alive = true;
    const check = () => void probeStorage().then((r) => alive && setStorageProblem(r.ok ? null : r.error.userMessage));
    check();
    window.addEventListener('online', check);
    return () => {
      alive = false;
      window.removeEventListener('online', check);
    };
  }, []);
  const { browserOnline, online, apiReachable, shellAvailable, pendingQueue, reviewQueue, queueReadError, syncing, syncNow, authRequired, offlineReadyAt } = useConnection();
  const location = useLocation();
  const [swUpdate, setSwUpdate] = useState<ServiceWorkerRegistration | null>(null);

  useEffect(() => {
    setSidebarOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    const timer = window.setInterval(() => setNow(new Date()), 30_000);
    const updateOperator = () => setOperatorName(getOperator());
    window.addEventListener('maternasense:settings-changed', updateOperator);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener('maternasense:settings-changed', updateOperator);
    };
  }, []);

  useEffect(() => {
    if (!helpOpen) return;
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setHelpOpen(false);
    };
    window.addEventListener('keydown', closeOnEscape);
    return () => window.removeEventListener('keydown', closeOnEscape);
  }, [helpOpen]);

  useEffect(() => {
    const h = (e: Event) => setSwUpdate((e as CustomEvent).detail as ServiceWorkerRegistration);
    window.addEventListener('maternasense:sw-update', h);
    return () => window.removeEventListener('maternasense:sw-update', h);
  }, []);

  const pageTitle = TITLES.find(([re]) => re.test(location.pathname))?.[1] ?? 'MaternaSense AI';
  const state = deriveConnectionState({ syncing, browserOnline, apiReachable });
  const pillStyle = {
    online: 'border-emerald-300/70 bg-emerald-50 text-emerald-800 dark:border-emerald-800/70 dark:bg-emerald-950/50 dark:text-emerald-300',
    syncing: 'border-sky-300 bg-sky-50 text-sky-800 dark:border-sky-800 dark:bg-sky-950/50 dark:text-sky-300',
    'browser-offline': 'border-amber-400 bg-amber-50 text-amber-900 dark:border-amber-700 dark:bg-amber-950/50 dark:text-amber-200',
    'backend-unavailable': 'border-amber-400 bg-amber-50 text-amber-900 dark:border-amber-700 dark:bg-amber-950/50 dark:text-amber-200',
  }[state];
  const statusText = {
    online: 'Backend reachable',
    syncing: 'Synchronising',
    'browser-offline': 'Browser offline',
    'backend-unavailable': 'Backend unavailable',
  }[state];

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900 dark:bg-[#091321] dark:text-slate-100">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-white focus:px-3 focus:py-2 focus:text-sm focus:shadow">
        Skip to content
      </a>
      {sidebarOpen && (
        <button
          type="button"
          className="fixed inset-0 z-30 bg-slate-950/75 lg:hidden"
          aria-label="Close navigation"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside
        className={`mobile-sidebar no-print fixed inset-y-0 left-0 z-40 flex w-[256px] flex-col border-r border-slate-200 bg-white shadow-[8px_0_30px_rgba(11,31,42,0.08)] transition-transform duration-150 dark:border-slate-800 dark:bg-[#0c1726] lg:sticky lg:top-0 lg:h-screen ${sidebarOpen ? 'mobile-sidebar-open' : 'mobile-sidebar-hidden'}`}
        aria-label="Primary"
      >
        <div className="flex h-[76px] items-center justify-between border-b border-slate-200 px-5 dark:border-slate-800">
          <div className="flex items-center gap-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-500/15 text-sky-300 ring-1 ring-sky-400/25">
              <Activity className="h-5 w-5" aria-hidden="true" />
            </span>
            <div className="leading-tight">
              <div className="text-[16px] font-semibold tracking-tight text-midnight dark:text-white">MaternaSense</div>
              <div className="mt-1 text-[9px] font-semibold uppercase tracking-[0.16em] text-amber-700 dark:text-amber-300">Research prototype</div>
            </div>
          </div>
          <button type="button" onClick={() => setSidebarOpen(false)} className="rounded p-1 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800 lg:hidden" aria-label="Close navigation">
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-5" aria-label="Main navigation">
          <p className="mb-2 px-3 text-[10px] font-bold uppercase tracking-[0.16em] text-slate-500 dark:text-slate-500">
            Workspace
          </p>
          <div className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const showTools = item.group === 'Tools' && NAV_ITEMS[NAV_ITEMS.indexOf(item) - 1]?.group !== 'Tools';
            return (
              <div key={item.to}>
                {showTools && (
                  <p className="mb-2 mt-6 px-3 text-[10px] font-bold uppercase tracking-[0.16em] text-slate-500 dark:text-slate-500">
                    Tools
                  </p>
                )}
                <NavLink
                  to={item.to}
                  end={item.exact}
                  onClick={() => setSidebarOpen(false)}
                  className={({ isActive }) =>
                    `group relative flex min-h-10 items-center gap-3 rounded-lg px-3 text-[13px] font-medium transition-colors ${
                      isActive
                        ? 'bg-sky-500/15 text-sky-800 ring-1 ring-sky-700/10 dark:text-sky-200 dark:ring-sky-400/20'
                        : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800/70 dark:hover:text-slate-100'
                    }`
                  }
                >
                  <Icon className="h-[17px] w-[17px] shrink-0" aria-hidden />
                  <span>{navLabel(item.to, language)}</span>
                </NavLink>
              </div>
            );
          })}
          </div>
        </nav>

        <div className="space-y-3 border-t border-slate-200 p-3 dark:border-slate-800">
          <button
            type="button"
            onClick={() => setHelpOpen(true)}
            className="flex min-h-10 w-full items-center gap-3 rounded-lg px-3 text-left text-[13px] font-medium text-slate-600 transition-colors hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800/70 dark:hover:text-slate-100"
          >
            <CircleHelp className="h-[17px] w-[17px]" aria-hidden="true" />
            Help & Support
          </button>
          <div className="rounded-lg border border-amber-300/60 bg-amber-50/80 p-3 text-[11px] leading-relaxed text-amber-900 dark:border-amber-800/60 dark:bg-amber-950/25 dark:text-amber-200">
            <div className="mb-1.5 flex items-center gap-1.5 font-semibold">
              <ShieldAlert className="h-3.5 w-3.5 shrink-0" />
              Not a medical device
            </div>
            Controlled research prototype. Synthetic data only; not clinically validated.
          </div>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="no-print sticky top-0 z-20 flex min-h-[76px] items-center justify-between gap-3 border-b border-slate-200 bg-white/95 px-4 shadow-[0_1px_14px_rgba(3,10,20,0.07)] backdrop-blur dark:border-slate-800 dark:bg-[#0c1726]/95 lg:px-7">
          <div className="flex min-w-0 items-center gap-3">
            <button type="button" onClick={() => setSidebarOpen(true)} className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 lg:hidden" aria-label="Open navigation">
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <div className="truncate text-[13px] font-semibold tracking-tight text-midnight dark:text-slate-100 sm:text-[15px]">
                AI-Assisted Labour Monitoring & Early Warning
              </div>
              <div className="hidden text-[10px] text-slate-500 dark:text-slate-400 sm:block">
                Research prototype · rule-based review of stored observations · synthetic data only
              </div>
              <div className="sr-only">{pageTitle}</div>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            <div className="hidden text-right md:block">
              <div className="text-[11px] font-semibold text-slate-700 dark:text-slate-200">
                {now.toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric' })}
              </div>
              <div className="text-[10px] tabular-nums text-slate-500 dark:text-slate-400">
                {now.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })}
              </div>
            </div>
            <div className="hidden border-l border-slate-200 pl-3 text-right dark:border-slate-700 xl:block">
              <div className="text-[11px] text-slate-500 dark:text-slate-400">Self-declared operator</div>
              <div className="max-w-32 truncate text-xs font-semibold text-slate-800 dark:text-slate-200">{operatorName}</div>
            </div>
            {(pendingQueue.length > 0 || reviewQueue.length > 0) && (
              <Link
                to="/settings#sync"
                className="inline-flex items-center gap-2 rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-2 text-xs font-semibold text-amber-900 hover:bg-amber-100 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-200"
                title="Open the synchronisation queue"
              >
                <span className="tabular-nums">{pendingQueue.length + reviewQueue.length}</span>
                <span className="hidden sm:inline">{reviewQueue.length > 0 ? 'Need review' : 'Pending sync'}</span>
              </Link>
            )}
            {online && pendingQueue.length > 0 && (
              <button type="button" onClick={() => void syncNow(true)} disabled={syncing} className="inline-flex items-center gap-1.5 rounded-lg bg-sky-600 px-3 py-2 text-xs font-semibold text-white hover:bg-sky-500 disabled:opacity-60">
                <RefreshCw className={`h-3 w-3 ${syncing ? 'animate-spin' : ''}`} /> Sync now
              </button>
            )}
            <div
              role="status"
              data-testid="connection-status"
              data-state={state}
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1.5 text-[11px] font-semibold ${pillStyle}`}
              title={state === 'browser-offline' ? 'Browser is offline; static shell and cached data may be available' : state === 'backend-unavailable' ? 'Browser is online, but the backend health check is unavailable' : 'Backend health check succeeded'}
            >
              {state === 'browser-offline' || state === 'backend-unavailable' ? <WifiOff className="h-3.5 w-3.5" /> : state === 'syncing' ? <RefreshCw className="h-3.5 w-3.5 animate-spin" /> : <Wifi className="h-3.5 w-3.5" />}
              <span>{statusText}</span>
            </div>
            <label className="sr-only" htmlFor="interface-language">{t('language', language)}</label>
            <select id="interface-language" value={language} onChange={(event) => { const next = event.target.value as InterfaceLanguage; setLanguage(next); setLanguageState(next); }} className="h-9 rounded-lg border border-slate-200 bg-white px-2 text-[11px] font-semibold text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200" title={t('language', language)}>
              <option value="en">English</option>
              <option value="hi">हिन्दी</option>
              <option value="gu">ગુજરાતી</option>
            </select>
            <button type="button" onClick={toggleTheme} className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700" aria-label="Toggle color theme">
              {theme === 'light' ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </button>
          </div>
        </header>

        {(state === 'browser-offline' || state === 'backend-unavailable') && (
          <div role="alert" data-testid="offline-banner" className="no-print flex flex-wrap items-center gap-x-3 border-b border-amber-300 bg-amber-50 px-4 py-2 text-[13px] text-amber-950 dark:border-amber-900 dark:bg-amber-950/50 dark:text-amber-100 lg:px-6">
            <strong>{state === 'browser-offline' ? 'Browser offline.' : 'Backend unavailable.'}</strong>
            <span>
              {state === 'browser-offline'
                ? `Static application shell ${shellAvailable ? 'is available' : 'is not confirmed available'}; browser network access is unavailable. `
                : 'The browser has network access, but the backend did not pass its health check. '}
              Showing the copy stored on this device{offlineReadyAt ? ` (refreshed ${formatDateTime(offlineReadyAt)})` : ' - none stored yet'}. Supported observations, alert actions and handovers may be saved on this device and sent when a reachable backend returns. Other devices' changes are not visible.
            </span>
          </div>
        )}
        {storageProblem && (
          <div role="alert" className="no-print flex items-center gap-2 border-b border-rose-300 bg-rose-50 px-4 py-2 text-[13px] text-rose-900 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-100 lg:px-6">
            {storageProblem} Changes made while offline will be refused, not saved.
          </div>
        )}
        {queueReadError && (
          <div role="alert" className="no-print border-b border-rose-300 bg-rose-50 px-4 py-2 text-[13px] text-rose-900 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-100 lg:px-6">
            {queueReadError}
          </div>
        )}
        {authRequired && (
          <div role="alert" className="no-print flex items-center gap-2 border-b border-rose-300 bg-rose-50 px-4 py-2 text-[13px] text-rose-900 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-100 lg:px-6">
            <KeyRound className="h-4 w-4" /> The backend requires an access token.
            <Link to="/settings#access" className="font-semibold underline">Enter it in Settings</Link>
          </div>
        )}
        {swUpdate && (
          <div className="no-print flex items-center gap-3 border-b border-sky-200 bg-sky-50 px-4 py-2 text-[13px] text-sky-900 dark:border-sky-900 dark:bg-sky-950/50 dark:text-sky-100 lg:px-6">
            <DownloadCloud className="h-4 w-4" /> A new version of the app is ready.
            <button
              type="button"
              className="rounded bg-sky-700 px-2 py-0.5 text-xs font-semibold text-white"
              onClick={() => {
                swUpdate.waiting?.postMessage('SKIP_WAITING');
                navigator.serviceWorker.addEventListener('controllerchange', () => window.location.reload(), { once: true });
              }}
            >
              Reload to update
            </button>
          </div>
        )}

        <main id="main" className="flex-1 p-4 sm:p-5 lg:p-7 xl:px-9">
          <Outlet />
        </main>
      </div>
      {helpOpen && (
        <div
          className="no-print fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-sm"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setHelpOpen(false);
          }}
        >
          <section
            role="dialog"
            aria-modal="true"
            aria-labelledby="help-dialog-title"
            className="w-full max-w-lg rounded-2xl border border-slate-700 bg-[#111d2d] p-5 shadow-2xl"
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <span className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-sky-500/15 text-sky-300">
                  <LifeBuoy className="h-5 w-5" aria-hidden="true" />
                </span>
                <h2 id="help-dialog-title" className="mt-3 text-lg font-semibold text-white">Help & Support</h2>
                <p className="mt-1 text-sm leading-6 text-slate-300">
                  This controlled research prototype supports manual observation entry, rule-based alert workflows,
                  shift handovers, and local-first synchronization.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setHelpOpen(false)}
                className="rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-white"
                aria-label="Close help and support"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="mt-4 rounded-lg border border-amber-800/60 bg-amber-950/30 p-3 text-xs leading-5 text-amber-100">
              Not clinically validated. No automated diagnosis, predictive fetal distress detection, speech assistant,
              camera processing, CTG interpretation, or hospital integration is implemented.
            </div>
            <div className="mt-4 grid gap-2 sm:grid-cols-2">
              <Link onClick={() => setHelpOpen(false)} to="/labour-care-guide" className="rounded-lg border border-slate-700 px-3 py-2.5 text-sm font-medium text-slate-200 hover:border-sky-500/60 hover:bg-slate-800">
                Open manual observation entry
              </Link>
              <Link onClick={() => setHelpOpen(false)} to="/settings#sync" className="rounded-lg border border-slate-700 px-3 py-2.5 text-sm font-medium text-slate-200 hover:border-sky-500/60 hover:bg-slate-800">
                Review offline & sync status
              </Link>
              <Link onClick={() => setHelpOpen(false)} to="/signals" className="rounded-lg border border-slate-700 px-3 py-2.5 text-sm font-medium text-slate-200 hover:border-sky-500/60 hover:bg-slate-800 sm:col-span-2">
                Open signal upload & manual annotation
              </Link>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
