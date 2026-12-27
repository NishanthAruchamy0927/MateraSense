import { getLanguage, getOperator } from './appSettings';
import { api, request } from './api';

export type AssistantAction =
  | { type: 'open_page'; path: string; label: string }
  | { type: 'propose_task'; title: string; description: string | null; patient_id: string | null; patient_identifier: string | null; due_in_minutes: number | null };
export type ProposedTask = Extract<AssistantAction, { type: 'propose_task' }>;

export interface ChatTurn {
  role: 'user' | 'assistant';
  text: string;
  actions?: AssistantAction[];
}

const MAX_TURNS = 12;

/** The recent turns the backend accepts, starting with a question and ending with the newest one. */
export function toHistory(turns: ChatTurn[]): Array<{ role: ChatTurn['role']; text: string }> {
  const recent = turns.slice(-MAX_TURNS);
  const firstQuestion = recent.findIndex((turn) => turn.role === 'user');
  return firstQuestion < 0 ? [] : recent.slice(firstQuestion).map(({ role, text }) => ({ role, text: text.slice(0, 8000) }));
}

export const getAssistantStatus = () => request<{ configured: boolean; model: string }>('/agent/status');

export const askAssistant = (turns: ChatTurn[], currentPath: string, signal: AbortSignal) =>
  request<{ reply: string; actions: AssistantAction[]; tools_used: string[] }>('/agent/chat', {
    method: 'POST',
    signal,
    body: JSON.stringify({ messages: toHistory(turns), language: getLanguage(), current_path: currentPath.slice(0, 200) }),
  });

/** Called only from the confirm button on a draft. */
export async function createProposedTask(task: ProposedTask): Promise<void> {
  await api.createTask({
    patient_id: task.patient_id,
    title: task.title,
    description: task.description ?? undefined,
    owner: getOperator(),
    due_at: task.due_in_minutes === null ? null : new Date(Date.now() + task.due_in_minutes * 60_000).toISOString(),
  });
  window.dispatchEvent(new CustomEvent('maternasense:tasks-changed'));
}
