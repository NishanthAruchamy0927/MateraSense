import { afterEach, describe, expect, it, vi } from 'vitest';
import { askAssistant, toHistory, type ChatTurn } from '../src/services/assistant';

afterEach(() => vi.unstubAllGlobals());

describe('ward assistant client', () => {
  it('sends a bounded history that starts and ends with a question, without action data', () => {
    const turns: ChatTurn[] = Array.from({ length: 31 }, (_, i) => ({
      role: i % 2 ? 'assistant' : 'user', text: `t${i}`, actions: [{ type: 'open_page', path: '/alerts', label: 'Alerts' }],
    }));
    const history = toHistory(turns);
    expect(history.length).toBeLessThanOrEqual(12);
    expect(history[0].role).toBe('user');
    expect(history[history.length - 1]).toEqual({ role: 'user', text: 't30' });
  });

  it('talks only to the local backend', async () => {
    vi.stubGlobal('window', { dispatchEvent: () => true });
    const fetchMock = vi.fn(async (_url: string, _init?: RequestInit) => new Response(JSON.stringify({ reply: 'ok', actions: [], tools_used: [] })));
    vi.stubGlobal('fetch', fetchMock);
    await askAssistant([{ role: 'user', text: 'hi' }], '/alerts', new AbortController().signal);
    expect(fetchMock.mock.calls[0][0]).toBe('/api/v1/agent/chat');
    expect(JSON.parse(String(fetchMock.mock.calls[0][1]?.body)).current_path).toBe('/alerts');
  });
});
