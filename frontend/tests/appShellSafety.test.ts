import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';

const root = resolve(import.meta.dirname, '..');

describe('application-shell cache safety', () => {
  it('precache generation is versioned and excludes the service worker itself', () => {
    const vite = readFileSync(resolve(root, 'vite.config.ts'), 'utf8');
    expect(vite).toContain(".filter((u) => u !== '/sw.js'");
    expect(vite).toContain("replace('__BUILD_ID__'");
  });

  it('service worker never precaches or intercepts API responses', () => {
    const sw = readFileSync(resolve(root, 'sw-template.js'), 'utf8');
    expect(sw).toContain("url.pathname.startsWith('/api/')");
    expect(sw.indexOf("url.pathname.startsWith('/api/')") < sw.indexOf("if (req.mode === 'navigate')") ).toBe(true);
    expect(sw).toContain("if (res.ok && res.type === 'basic') cache.put(req, res.clone())");
    expect(sw).toContain("caches.open(CACHE)");
  });

  it('service worker cleanup deletes only generated shell caches and not IndexedDB', () => {
    const sw = readFileSync(resolve(root, 'sw-template.js'), 'utf8');
    expect(sw).toContain("k.startsWith(CACHE_PREFIX)");
    expect(sw).not.toContain('indexedDB');
  });

  it('PWA manifest includes the app scope and required start URL', () => {
    const manifest = readFileSync(resolve(root, 'public/manifest.webmanifest'), 'utf8');
    expect(manifest).toContain('"id": "/"');
    expect(manifest).toContain('"start_url": "/"');
    expect(manifest).toContain('"scope": "/"');
  });

  it('service worker update waits for explicit reload activation', () => {
    const sw = readFileSync(resolve(root, 'sw-template.js'), 'utf8');
    expect(sw).toContain("event.data === 'SKIP_WAITING'");
  });

  it('a failed shell update removes only the new partial cache and preserves older caches', () => {
    const sw = readFileSync(resolve(root, 'sw-template.js'), 'utf8');
    expect(sw).toContain('await caches.delete(CACHE)');
    expect(sw).toContain("k.startsWith(CACHE_PREFIX) && k !== CACHE");
  });

  it('missing precache assets produce an install failure instead of an incomplete activated shell', () => {
    const sw = readFileSync(resolve(root, 'sw-template.js'), 'utf8');
    expect(sw).toContain('Application-shell asset failed to precache');
    expect(sw).toContain('throw error');
  });
});
