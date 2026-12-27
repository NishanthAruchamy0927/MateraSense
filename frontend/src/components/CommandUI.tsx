import type { ReactNode } from 'react';
import { AlertCircle, CheckCircle2, Clock3, Minus } from 'lucide-react';

export function CommandPanel({
  children,
  className = '',
  ariaLabelledBy,
}: {
  children: ReactNode;
  className?: string;
  ariaLabelledBy?: string;
}) {
  return (
    <section className={`command-panel ${className}`} aria-labelledby={ariaLabelledBy}>
      {children}
    </section>
  );
}

export function PanelHeading({
  eyebrow,
  title,
  action,
}: {
  eyebrow?: string;
  title: string;
  action?: ReactNode;
}) {
  return (
    <div className="command-panel-heading">
      <div>
        {eyebrow && <div className="command-eyebrow">{eyebrow}</div>}
        <h2>{title}</h2>
      </div>
      {action}
    </div>
  );
}

export function MetricCard({
  label,
  value,
  note,
  tone = 'neutral',
  icon,
}: {
  label: string;
  value: string | number;
  note: string;
  tone?: 'neutral' | 'critical' | 'warning' | 'success' | 'info';
  icon?: ReactNode;
}) {
  const ToneIcon = tone === 'critical' ? AlertCircle : tone === 'warning' ? Clock3 : tone === 'success' ? CheckCircle2 : Minus;
  return (
    <article className={`command-metric command-metric-${tone}`}>
      <div className="command-metric-top">
        <span>{label}</span>
        <span className="command-metric-icon" aria-hidden="true">
          {icon ?? <ToneIcon />}
        </span>
      </div>
      <div className="command-metric-value">{value}</div>
      <div className="command-metric-note">{note}</div>
    </article>
  );
}

export function StatusPill({
  children,
  tone = 'neutral',
}: {
  children: ReactNode;
  tone?: 'neutral' | 'critical' | 'warning' | 'success' | 'info';
}) {
  return <span className={`command-status-pill command-status-${tone}`}>{children}</span>;
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="command-empty-state" role="status">
      <Minus aria-hidden="true" />
      <strong>{title}</strong>
      <span>{description}</span>
    </div>
  );
}
