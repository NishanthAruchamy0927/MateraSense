import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, HeartPulse } from 'lucide-react';
import { STARTER_QUESTIONS } from '../components/AssistantPanel';
import { api } from '../services/api';

const WORK = [
  { to: '/labour-care-guide', title: 'Record an observation', text: 'Values are checked before they are saved. Without a connection they wait on this device and sync later.' },
  { to: '/alerts', title: 'Work through alerts', text: 'See which demonstration rule fired and why, then acknowledge, escalate or resolve it.' },
  { to: '/handover', title: 'Hand over the shift', text: 'Build a summary from the stored records and confirm who received it.' },
];

/** Deterministic drawing, not patient data: a fetal heart rate line above a contraction line. */
function tracePath(kind: 'heart' | 'contraction'): string {
  const points: string[] = [];
  for (let x = 0; x <= 1200; x += 4) {
    const wave = Math.max(0, Math.sin((x / 1200) * Math.PI * 8 - 0.9)) ** 3;
    const y = kind === 'heart'
      ? 62 + Math.sin(x * 0.21) * 5 + Math.sin(x * 0.083) * 6 + Math.sin(x * 0.57) * 3 - wave * 16
      : 206 - wave * 48 + Math.sin(x * 0.3) * 1.2;
    points.push(`${x} ${y.toFixed(1)}`);
  }
  return `M${points.join('L')}`;
}
const HEART = tracePath('heart');
const CONTRACTION = tracePath('contraction');

export function Landing() {
  const [metrics, setMetrics] = useState<Record<string, number> | null>(null);
  useEffect(() => {
    let current = true;
    api.getDashboard().then((r) => current && !r.fromCache && setMetrics(r.data.metrics)).catch(() => undefined);
    return () => { current = false; };
  }, []);

  return (
    <div className="lp">
      <header className="lp-bar">
        <span className="lp-brand"><HeartPulse aria-hidden="true" /> MaternaSense</span>
        <Link to="/dashboard">Open dashboard</Link>
      </header>
      <main>
        <section className="lp-hero">
          <h1>See the whole labour ward, even when the network drops.</h1>
          <p>Observations, alerts and handover in one place, with an assistant that answers from the recorded data.</p>
          <div className="lp-actions">
            <Link className="lp-primary" to="/dashboard">Open dashboard <ArrowRight aria-hidden="true" /></Link>
            <Link className="lp-secondary" to="/dashboard" state={{ assistant: '' }}>Ask the ward</Link>
          </div>
        </section>
        <figure className="lp-strip">
          <svg viewBox="0 0 1200 230" preserveAspectRatio="none" aria-hidden="true">
            <path className="lp-heart" pathLength={1} d={HEART} />
            <path className="lp-contraction" pathLength={1} d={CONTRACTION} />
          </svg>
          <figcaption>Illustration of a monitoring strip. Not patient data.</figcaption>
        </figure>
        {metrics && (
          <dl className="lp-now" aria-label="Demo ward now">
            <div><dt>Active patients</dt><dd>{metrics.total_active_patients}</dd></div>
            <div><dt>Open alerts</dt><dd>{metrics.active_alerts}</dd></div>
            <div><dt>Overdue observations</dt><dd>{metrics.overdue_observations}</dd></div>
          </dl>
        )}
        <section className="lp-ask">
          <div>
            <h2>Ask instead of searching</h2>
            <p>The assistant looks up beds, alerts and tasks, opens the right page and drafts reminders. Nothing is saved until you confirm it.</p>
          </div>
          <ul>
            {STARTER_QUESTIONS.map((q) => (
              <li key={q}><Link to="/dashboard" state={{ assistant: q }}>{q}<ArrowRight aria-hidden="true" /></Link></li>
            ))}
          </ul>
        </section>
        <section className="lp-work">
          {WORK.map((item) => (
            <Link key={item.to} to={item.to}><h3>{item.title}</h3><p>{item.text}</p></Link>
          ))}
        </section>
      </main>
      <footer className="lp-foot">Research prototype with synthetic data. Not a medical device and not for clinical decisions. The assistant sends the data it reads to Google Gemini.</footer>
    </div>
  );
}
