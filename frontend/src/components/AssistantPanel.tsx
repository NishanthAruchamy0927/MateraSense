import { useEffect, useRef, useState, type FormEvent } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { ArrowRight, MessageSquareText, Plus, SendHorizontal, X } from 'lucide-react';
import { useConnection } from '../hooks/useConnection';
import { ApiError } from '../services/api';
import { askAssistant, createProposedTask, getAssistantStatus, type AssistantAction, type ChatTurn, type ProposedTask } from '../services/assistant';

export const STARTER_QUESTIONS = [
  'Who is overdue for an observation?',
  'Summarise the open critical alerts',
  'What should I cover at handover?',
];

function TaskDraft({ task }: { task: ProposedTask }) {
  const [state, setState] = useState<'draft' | 'saving' | 'saved' | 'dismissed'>('draft');
  const [error, setError] = useState('');
  if (state === 'dismissed') return <p className="as-note">Draft dismissed.</p>;
  const save = async () => {
    setState('saving');
    setError('');
    try {
      await createProposedTask(task);
      setState('saved');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'The task was not created. Try again.');
      setState('draft');
    }
  };
  return (
    <div className="as-draft">
      <strong>{task.title}</strong>
      {task.description && <p>{task.description}</p>}
      <p>
        {task.patient_identifier ?? 'Whole ward'} · {task.due_in_minutes === null ? 'No due time' : `Due ${task.due_in_minutes} min after you create it`}
      </p>
      {error && <p role="alert" className="as-error">{error}</p>}
      {state === 'saved' ? (
        <p role="status" className="as-saved">Task created</p>
      ) : (
        <div className="as-draft-buttons">
          <button type="button" className="as-primary" disabled={state === 'saving'} onClick={() => void save()}>
            {state === 'saving' ? 'Creating…' : 'Create task'}
          </button>
          <button type="button" className="as-quiet" disabled={state === 'saving'} onClick={() => setState('dismissed')}>Dismiss</button>
        </div>
      )}
    </div>
  );
}

export function AssistantPanel() {
  const location = useLocation();
  const navigate = useNavigate();
  const { browserOnline, apiReachable } = useConnection();
  const [open, setOpen] = useState(false);
  const [configured, setConfigured] = useState<boolean | null>(null);
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [draft, setDraft] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [chatId, setChatId] = useState(0);
  const pending = useRef<AbortController | null>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  const launcher = useRef<HTMLButtonElement>(null);
  const end = useRef<HTMLDivElement>(null);
  const available = browserOnline && apiReachable && configured === true;

  // The landing page hands over with router state; clear it so a reload does not reopen the panel.
  useEffect(() => {
    const handoff = (location.state as { assistant?: string } | null)?.assistant;
    if (handoff === undefined) return;
    setOpen(true);
    setDraft(handoff);
    navigate(location.pathname + location.search + location.hash, { replace: true, state: null });
  }, [location, navigate]);

  useEffect(() => {
    if (!open || !apiReachable) return;
    let current = true;
    getAssistantStatus().then((s) => current && setConfigured(s.configured)).catch(() => undefined);
    return () => { current = false; };
  }, [open, apiReachable]);

  useEffect(() => { if (open) input.current?.focus(); }, [open, available]);
  useEffect(() => { end.current?.scrollIntoView({ block: 'nearest' }); }, [turns, busy, error]);
  useEffect(() => () => pending.current?.abort(), []);

  const close = () => { setOpen(false); window.setTimeout(() => launcher.current?.focus()); };

  const send = async (question: string) => {
    const text = question.trim();
    if (!text || busy || !available) return;
    const next: ChatTurn[] = [...turns, { role: 'user', text }];
    const controller = new AbortController();
    pending.current = controller;
    setTurns(next);
    setDraft('');
    setError('');
    setBusy(true);
    try {
      const answer = await askAssistant(next, location.pathname, controller.signal);
      if (!controller.signal.aborted) setTurns([...next, { role: 'assistant', text: answer.reply, actions: answer.actions }]);
    } catch (err) {
      if (controller.signal.aborted) return;
      setTurns(turns);
      setDraft(text);
      setError(err instanceof ApiError ? err.message : 'The assistant could not answer. Try again.');
    } finally {
      if (pending.current === controller) { pending.current = null; setBusy(false); }
    }
  };

  const reset = () => {
    pending.current?.abort();
    pending.current = null;
    setBusy(false);
    setTurns([]);
    setError('');
    setChatId((id) => id + 1);
    input.current?.focus();
  };

  const openPage = (action: Extract<AssistantAction, { type: 'open_page' }>) => {
    navigate(action.path);
    if (window.matchMedia('(max-width: 760px)').matches) setOpen(false);
  };

  if (!open) {
    return (
      <button ref={launcher} type="button" className="as-launcher no-print" onClick={() => setOpen(true)}>
        <MessageSquareText aria-hidden="true" /> Ask the ward
      </button>
    );
  }

  const blocked = !browserOnline || !apiReachable
    ? 'The assistant needs a connection. The rest of the app still works offline.'
    : configured === false
      ? 'The assistant is off. Add GEMINI_API_KEY to backend/.env and restart the backend.'
      : '';

  return (
    <section className="as-panel no-print" role="dialog" aria-label="Ward assistant" onKeyDown={(e) => e.key === 'Escape' && close()}>
      <header>
        <h2>Ward assistant</h2>
        <button type="button" className="cc-icon-button" onClick={reset} aria-label="Start a new chat" title="New chat"><Plus /></button>
        <button type="button" className="cc-icon-button" onClick={close} aria-label="Close assistant"><X /></button>
      </header>
      <div className="as-log" role="log" aria-live="polite" key={chatId}>
        {turns.length === 0 && (
          <div className="as-empty">
            <p>Ask about recorded observations, alerts and tasks on the demo ward.</p>
            {STARTER_QUESTIONS.map((q) => (
              <button key={q} type="button" disabled={!available || busy} onClick={() => void send(q)}>{q}</button>
            ))}
          </div>
        )}
        {turns.map((turn, i) => (
          <div key={i} className={`as-turn as-${turn.role}`}>
            <p>{turn.text.replace(/\*\*/g, '')}</p>
            {turn.actions?.map((action, n) => action.type === 'open_page' ? (
              <button key={n} type="button" className="as-open" onClick={() => openPage(action)}>Open {action.label} <ArrowRight aria-hidden="true" /></button>
            ) : (
              <TaskDraft key={n} task={action} />
            ))}
          </div>
        ))}
        {busy && <p className="as-note">Checking the ward records…</p>}
        {error && <p role="alert" className="as-error">{error}</p>}
        <div ref={end} />
      </div>
      {blocked && <p role="status" className="as-blocked">{blocked}</p>}
      <form onSubmit={(e: FormEvent) => { e.preventDefault(); void send(draft); }}>
        <textarea
          ref={input}
          rows={2}
          maxLength={2000}
          value={draft}
          disabled={!available}
          aria-label="Your question"
          placeholder="Ask about a bed or patient"
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); void send(draft); }
          }}
        />
        <button type="submit" className="as-send" disabled={!available || busy || !draft.trim()} aria-label="Send question"><SendHorizontal /></button>
      </form>
      <p className="as-privacy">Questions and the ward data they need go to Google Gemini. Synthetic data only. Not clinical advice.</p>
    </section>
  );
}
