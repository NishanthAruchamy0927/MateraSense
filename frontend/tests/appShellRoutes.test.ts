import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { isSupportedStaticRoute } from '../src/utils/connectionStatus';

const root = resolve(import.meta.dirname, '..');

describe('offline app-shell route fallback', () => {
  it('all application routes listed in App.tsx are covered by supported route logic', () => {
    const app = readFileSync(resolve(root, 'src/App.tsx'), 'utf8');
    for (const route of ['/', '/dashboard', '/patients', '/labour-care-guide', '/alerts', '/tasks', '/handover', '/signals', '/ctg-research', '/settings']) {
      expect(app).toContain(route);
      expect(isSupportedStaticRoute(route)).toBe(true);
    }
  });

  it('patient detail paths are covered but API paths are not', () => {
    expect(isSupportedStaticRoute('/patients/MS-SYN-001')).toBe(true);
    expect(isSupportedStaticRoute('/patients/MS-SYN-001/timeline')).toBe(true);
    expect(isSupportedStaticRoute('/api/v1/patients/MS-SYN-001')).toBe(false);
  });

  it('service worker navigation handler distinguishes supported shell routes', () => {
    const sw = readFileSync(resolve(root, 'sw-template.js'), 'utf8');
    expect(sw).toContain('isAppShellRoute(url.pathname)');
    expect(sw).toContain("'/dashboard'");
    expect(sw).toContain("req.mode === 'navigate'");
    expect(sw).toContain("cache.match('/index.html')");
  });

  it('missing shell response provides an explicit offline failure instead of API data', () => {
    const sw = readFileSync(resolve(root, 'sw-template.js'), 'utf8');
    expect(sw).toContain('Offline and the app has not been cached yet');
    expect(sw).not.toContain('cache.match(\'/api');
  });
});
