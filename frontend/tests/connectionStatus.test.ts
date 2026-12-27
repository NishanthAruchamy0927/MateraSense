import { describe, expect, it } from 'vitest';
import { deriveConnectionState, isSupportedStaticRoute } from '../src/utils/connectionStatus';

describe('application connection status', () => {
  it('distinguishes browser offline from backend-unavailable', () => {
    expect(deriveConnectionState({ syncing: false, browserOnline: false, apiReachable: false })).toBe('browser-offline');
    expect(deriveConnectionState({ syncing: false, browserOnline: true, apiReachable: false })).toBe('backend-unavailable');
  });

  it('requires both browser and backend reachability for a green status', () => {
    expect(deriveConnectionState({ syncing: false, browserOnline: true, apiReachable: true })).toBe('online');
    expect(deriveConnectionState({ syncing: true, browserOnline: true, apiReachable: true })).toBe('syncing');
  });

  it('recognizes every supported static shell route and patient detail routes', () => {
    expect(isSupportedStaticRoute('/')).toBe(true);
    expect(isSupportedStaticRoute('/dashboard')).toBe(true);
    expect(isSupportedStaticRoute('/patients')).toBe(true);
    expect(isSupportedStaticRoute('/patients/p1')).toBe(true);
    expect(isSupportedStaticRoute('/labour-care-guide')).toBe(true);
    expect(isSupportedStaticRoute('/alerts')).toBe(true);
    expect(isSupportedStaticRoute('/tasks')).toBe(true);
    expect(isSupportedStaticRoute('/handover')).toBe(true);
    expect(isSupportedStaticRoute('/signals')).toBe(true);
    expect(isSupportedStaticRoute('/ctg-research')).toBe(true);
    expect(isSupportedStaticRoute('/settings')).toBe(true);
  });

  it('does not classify API paths as static app routes', () => {
    expect(isSupportedStaticRoute('/api/v1/patients')).toBe(false);
    expect(isSupportedStaticRoute('/openapi.json')).toBe(false);
  });
});
