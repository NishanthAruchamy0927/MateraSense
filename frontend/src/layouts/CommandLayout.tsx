import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  ClipboardCheck,
  ClipboardList,
  CircleHelp,
  FileBarChart,
  HeartPulse,
  Menu,
  RefreshCw,
  Settings,
  Server,
  ShieldAlert,
  Users,
  Wifi,
  WifiOff,
  X,
} from "lucide-react";
import { AssistantPanel } from "../components/AssistantPanel";
import { useConnection } from "../hooks/useConnection";
import { getOperator } from "../services/appSettings";
import {
  getLanguage,
  setLanguage,
  t,
  type InterfaceLanguage,
} from "../utils/i18n";

const NAV = [
  { to: "/dashboard", label: "Labour Dashboard", icon: Activity, exact: true },
  { to: "/patients", label: "Patient Records", icon: Users },
  { to: "/labour-care-guide", label: "Observations", icon: HeartPulse },
  { to: "/alerts", label: "Alerts & Escalations", icon: AlertTriangle },
  { to: "/tasks", label: "Tasks", icon: ClipboardList },
  { to: "/handover", label: "Shift Handover", icon: ClipboardCheck },
  { to: "/settings#audit", label: "Reports", icon: FileBarChart },
  { to: "/settings", label: "Settings", icon: Settings },
];

function navLabel(to: string, language: InterfaceLanguage): string {
  if (to === "/dashboard") return t("dashboard", language);
  if (to === "/patients") return t("patients", language);
  if (to === "/labour-care-guide")
    return language === "en" ? "Observations" : t("labourCareGuide", language);
  if (to === "/alerts") return t("alerts", language);
  if (to === "/tasks")
    return language === "en" ? "Tasks" : language === "hi" ? "कार्य" : "કાર્યો";
  if (to === "/handover")
    return language === "en" ? "Shift Handover" : t("handover", language);
  if (to === "/settings#audit")
    return language === "en"
      ? "Reports"
      : language === "hi"
        ? "रिपोर्ट्स"
        : "રિપોર્ટ્સ";
  if (to === "/settings") return t("settings", language);
  return "Workspace";
}

export function CommandLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [helpOpen, setHelpOpen] = useState(false);
  const [now, setNow] = useState(() => new Date());
  const [language, setLanguageState] = useState<InterfaceLanguage>(() =>
    getLanguage(),
  );
  const location = useLocation();
  const operator = getOperator();
  const {
    browserOnline,
    apiReachable,
    syncing,
    pendingQueue,
    reviewQueue,
    syncNow,
  } = useConnection();

  useEffect(() => {
    const timer = window.setInterval(() => setNow(new Date()), 30_000);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    setSidebarOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!helpOpen) return;
    const close = (event: KeyboardEvent) =>
      event.key === "Escape" && setHelpOpen(false);
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [helpOpen]);

  const changeLanguage = (value: string) => {
    const next = value as InterfaceLanguage;
    setLanguage(next);
    setLanguageState(next);
  };

  const connected = browserOnline && apiReachable;
  const pendingCount = pendingQueue.length + reviewQueue.length;

  return (
    <div className="cc-app">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-[80] focus:rounded focus:bg-white focus:px-3 focus:py-2 focus:text-slate-900"
      >
        Skip to content
      </a>

      {sidebarOpen && (
        <button
          type="button"
          className="cc-sidebar-backdrop"
          aria-label="Close navigation"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <div className="cc-shell">
        <aside
          className={`cc-sidebar ${sidebarOpen ? "open" : ""}`}
          aria-label="Primary navigation"
        >
          <div className="cc-brand">
            <div className="cc-brand-mark">
              <HeartPulse aria-hidden="true" />
            </div>
            <div>
              <div className="cc-brand-name">MaternaSense</div>
              <div className="cc-brand-sub">Research prototype</div>
            </div>
            <button
              type="button"
              className="cc-icon-button cc-mobile-menu ml-auto"
              onClick={() => setSidebarOpen(false)}
              aria-label="Close navigation"
            >
              <X />
            </button>
          </div>

          <nav className="cc-nav" aria-label="Main navigation">
            <div className="cc-nav-label">Clinical command</div>
            {NAV.map((item) => {
              const Icon = item.icon;
              const active =
                item.to === "/settings#audit"
                  ? location.pathname === "/settings"
                  : item.exact
                    ? location.pathname === item.to
                    : location.pathname.startsWith(item.to);
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setSidebarOpen(false)}
                  className={`cc-nav-link ${active ? "active" : ""}`}
                  aria-current={active ? "page" : undefined}
                >
                  <Icon className="cc-nav-icon" aria-hidden="true" />
                  <span>{navLabel(item.to, language)}</span>
                </NavLink>
              );
            })}
          </nav>

          <div className="cc-sidebar-footer">
            <button
              type="button"
              className="cc-nav-link w-full"
              onClick={() => setHelpOpen(true)}
            >
              <CircleHelp className="cc-nav-icon" aria-hidden="true" />
              <span>Help & Support</span>
            </button>
            <div className="cc-device-state">
              <ShieldAlert aria-hidden="true" />
              <span>
                Research prototype • Synthetic data only • Not for clinical
                decision-making
              </span>
            </div>
          </div>
        </aside>

        <div className="cc-main">
          <header className="cc-header">
            <div className="flex min-w-0 items-center gap-3">
              <button
                type="button"
                className="cc-icon-button cc-mobile-menu"
                onClick={() => setSidebarOpen(true)}
                aria-label="Open navigation"
              >
                <Menu />
              </button>
              <div className="cc-header-title">
                <h1>AI-Assisted Labour Monitoring and Early Warning</h1>
                <p>
                  Digital Labour Monitoring • Rule-Based Early Warnings •
                  Offline-Capable Research Prototype
                </p>
              </div>
            </div>

            <div className="cc-header-actions">
              <div className="cc-now">
                <strong>
                  {now.toLocaleDateString(undefined, {
                    weekday: "short",
                    month: "short",
                    day: "numeric",
                  })}
                </strong>
                <span>
                  {now.toLocaleTimeString(undefined, {
                    hour: "2-digit",
                    minute: "2-digit",
                  })}{" "}
                  • {operator}
                </span>
              </div>
              {pendingCount > 0 && (
                <Link
                  to="/settings#sync"
                  className="cc-icon-button"
                  title={`${pendingCount} pending or review sync item(s)`}
                  aria-label={`${pendingCount} sync items`}
                >
                  <RefreshCw className={syncing ? "animate-spin" : ""} />
                </Link>
              )}
              {browserOnline && pendingQueue.length > 0 && (
                <button
                  type="button"
                  data-testid="sync-now"
                  className="cc-icon-button"
                  title="Synchronise now"
                  aria-label="Synchronise now"
                  onClick={() => void syncNow(true)}
                >
                  <RefreshCw className={syncing ? "animate-spin" : ""} />
                </button>
              )}
              <select
                id="interface-language"
                className="cc-language"
                value={language}
                onChange={(event) => changeLanguage(event.target.value)}
                aria-label="Interface language"
              >
                <option value="en">English</option>
                <option value="hi">हिन्दी</option>
                <option value="gu">ગુજરાતી</option>
              </select>
              <div
                role="status"
                data-testid="connection-status"
                data-state={browserOnline ? "online" : "offline"}
                className={`command-status-pill ${browserOnline ? "command-status-success" : "command-status-warning"}`}
                title={
                  browserOnline
                    ? "Browser reports network connectivity"
                    : "Browser reports no network connectivity"
                }
              >
                {browserOnline ? <Wifi /> : <WifiOff />}
                <span>Internet: {browserOnline ? "Online" : "Offline"}</span>
              </div>
              <div
                role="status"
                data-testid="local-system-status"
                data-state={apiReachable ? "online" : "unavailable"}
                className={`command-status-pill ${apiReachable ? "command-status-success" : "command-status-warning"}`}
                title={
                  apiReachable
                    ? "Local FastAPI and database health check succeeded"
                    : "Local backend health check unavailable"
                }
              >
                <Server aria-hidden="true" />
                <span>
                  Local System: {apiReachable ? "Online" : "Unavailable"}
                </span>
              </div>
            </div>
          </header>

          <main id="main" className="cc-content">
            {!connected && (
              <div
                data-testid="offline-banner"
                role="status"
                className="mb-3 rounded-lg border border-amber-500/30 bg-amber-950/30 px-3 py-2 text-xs text-amber-100"
              >
                {browserOnline
                  ? "Backend unavailable — locally stored work remains available."
                  : "Browser offline — locally stored work remains available."}
              </div>
            )}
            <Outlet />
          </main>
        </div>
      </div>

      <AssistantPanel />

      {helpOpen && (
        <div
          className="fixed inset-0 z-[70] grid place-items-center bg-slate-950/75 p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="cc-help-title"
        >
          <div className="w-full max-w-md rounded-xl border border-[#263c58] bg-[#101e30] p-5 text-[#edf6ff] shadow-2xl">
            <div className="flex items-center justify-between">
              <h2 id="cc-help-title" className="text-sm font-bold">
                Prototype help
              </h2>
              <button
                type="button"
                className="cc-icon-button"
                onClick={() => setHelpOpen(false)}
                aria-label="Close help"
              >
                <X />
              </button>
            </div>
            <p className="mt-4 text-xs leading-6 text-[#9db0c7]">
              MaternaSense is a synthetic-data research prototype. Existing
              dashboard values, alerts and records come from the local
              application database or its offline copy. Operator names are
              self-declared. No clinical prediction or monitor integration is
              active.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
