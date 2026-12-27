# Stage36 — Offline Application Shell Hardening

**Audit and implementation date:** 2026-12-14  
**Project root:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Final status:** `OFFLINE SHELL VERIFIED WITH LIMITATIONS`

## 1. Executive summary

Stage36 hardened the existing PWA application shell without implementing edge synchronization, authentication, or clinical database changes. The existing versioned service-worker cache, same-origin SPA shell, IndexedDB outbox, and API-bypass policy were retained and extended surgically.

The production build now:

- precaches the index document, manifest, JavaScript, CSS, fonts, icons, and static assets in a content-derived shell cache;
- rejects/cleans a failed cache upgrade instead of activating an incomplete shell cache;
- allows direct navigation fallback only for the supported application routes and patient-detail routes;
- returns an explicit non-shell/offline response for unsupported routes rather than serving API data;
- continues to bypass `/api/`, `/docs`, and `/openapi.json` in the service worker;
- distinguishes browser-offline, browser-online/backend-unavailable, syncing, and backend-reachable states in the UI;
- preserves IndexedDB records when shell caches are deleted or upgraded.

Verification passed for TypeScript, 71 frontend unit tests, 15 focused offline-shell tests, production build, and automated Chromium browser route simulation. The browser test verified every listed static route and direct patient-detail fallback HTTP 200 after warm-load and network disconnection.

## 2. Mandatory reports read

Read completely:

- `research/STAGE34_OFFLINE_ARCHITECTURE_AUDIT.md`
- `research/STAGE35_EDGE_ARCHITECTURE_DESIGN.md`
- `research/STAGE35A_ARCHITECTURE_DECISION_CLOSURE.md`

Existing implementation and evidence reviewed:

- `frontend/sw-template.js`
- `frontend/vite.config.ts`
- `frontend/public/manifest.webmanifest`
- `frontend/src/main.tsx`
- `frontend/src/App.tsx`
- `frontend/src/services/db.ts`
- `frontend/src/services/offlineCache.ts`
- `frontend/src/services/outbox.ts`
- `frontend/src/services/sync.ts`
- `frontend/src/hooks/useConnection.tsx`
- `frontend/src/layouts/AppLayout.tsx`
- `frontend/tests/offline.test.ts`
- `research/STAGE24_FINAL_E2E_COMPLETION_REPORT.md`
- `research/STAGE31_CONTROLLED_OFFLINE_CAPABILITY_VERIFICATION_REPORT.md`

## 3. Existing behavior established before changes

Before Stage36 changes:

- The PWA already used production-only service-worker registration.
- Vite emitted `/sw.js` with a content-derived build ID.
- Static assets and `/index.html` were precached.
- Navigation responses used `/index.html` for SPA route fallback.
- `/api/`, `/docs`, and `/openapi.json` were not cached by the service worker.
- IndexedDB used separate `cache`, `outbox`, and `meta` stores.
- The UI already showed pending/review and basic offline states.
- Existing frontend tests passed 56 unit tests.
- Existing Stage24 and Stage31 evidence demonstrated supported browser routes and queue behavior in synthetic Chromium runs.

## 4. Implemented application-shell changes

### 4.1 Service-worker precache hardening

Modified: `frontend/sw-template.js`

Changes:

- Added `maternasense-shell-` cache prefix and build-version cache name.
- Precache list now fetches `/`, `/index.html`, `/manifest.webmanifest`, all Vite assets, fonts, icons, and static PWA assets.
- Added critical asset fetching during install.
- Added failed-install cleanup: the new partial cache is deleted and the SW throws, leaving the previously activated cache available.
- Added activation cleanup that only deletes older `maternasense-shell-*` caches.
- IndexedDB is never cleared by service-worker cleanup.
- API and documentation paths remain outside the SW cache interception branch.

Missing-asset behavior is now fail-closed for a service-worker update: a missing/HTTP-failing precache entry prevents activation of an incomplete shell cache.

### 4.2 Offline route fallback

The service worker now defines an explicit supported route set:

- `/`
- `/patients`
- `/labour-care-guide`
- `/alerts`
- `/handover`
- `/signals`
- `/settings`
- `/patients/<patient-id>` and nested patient detail routes

Supported routes are served from cached `/index.html` when offline. Unsupported routes do not receive the SPA shell from the cache and do not receive patient/API data.

### 4.3 PWA manifest

Modified: `frontend/public/manifest.webmanifest`

Added:

- `id: "/"`

Existing name, scope, start URL, standalone display mode, theme, and icons were preserved.

### 4.4 Connection-status clarity

Modified:

- `frontend/src/hooks/useConnection.tsx`
- `frontend/src/layouts/AppLayout.tsx`
- `frontend/src/utils/connectionStatus.ts`

Backend reachability is no longer initialized from `navigator.onLine` alone. The UI now distinguishes:

- **Browser offline** — `navigator.onLine` is false.
- **Backend unavailable** — browser is online, but `/api/v1/health` did not respond successfully.
- **Synchronising** — a queue synchronization run is active.
- **Backend reachable** — both browser and backend health checks indicate reachability.

The offline banner now says which network condition applies and explicitly warns that cached records may be stale and other-device changes are not visible.

### 4.5 Cache safety

- Static shell caching does not include authentication tokens.
- API requests return before the generic static runtime cache branch.
- Patient and clinical API responses remain in IndexedDB rather than HTTP Cache Storage.
- Cache activation cleanup prefixes are limited to `maternasense-shell-*`.
- A failed update does not clear the old shell cache or IndexedDB.

## 5. Focused tests added

### 5.1 Unit tests

Added:

- `frontend/tests/connectionStatus.test.ts`
- `frontend/tests/appShellSafety.test.ts`
- `frontend/tests/appShellRoutes.test.ts`

These tests verify:

- browser-offline vs backend-unavailable status;
- green status only when browser and backend are reachable;
- supported static routes and patient-detail routes;
- API paths are not treated as shell routes;
- versioned cache names;
- API/cache separation;
- cleanup scope;
- failed update cleanup;
- missing precache asset failure;
- manifest and start URL;
- explicit reload activation.

A package script was added:

- `frontend/package.json`: `npm run test:offline-shell`

### 5.2 Browser evidence

Created:

- `research/stage36_offline_shell_evidence/stage36_offline_shell_test.py`
- `research/stage36_offline_shell_evidence/stage36_browser_results.json`
- Offline screenshots for dashboard, patient registry/detail, Labour Care Guide, alerts, handover, signals, settings, and backend-unavailable status.

The browser evidence script:

- warms the production app;
- waits for and verifies an activated service worker;
- inventories the shell cache entries;
- stores a synthetic IndexedDB outbox row;
- enables Chromium browser-offline mode;
- loads every supported route plus a synthetic patient-detail route;
- intercepts API traffic and verifies the backend-unavailable banner while browser network remains available;
- deletes shell caches and confirms the synthetic outbox row remains.

## 6. Test results

### 6.1 Automated unit tests

| Test area | Result |
|---|---|
| Focused offline-shell tests | 15 passed, 0 failed |
| Complete frontend unit suite | 71 passed, 0 failed |
| Existing offline sync/durability tests | Included in the 71 passing tests |
| TypeScript check | Passed |
| Production build | Passed |

Production build emitted JavaScript/CSS/assets and the new generated service worker with cache ID `68f8f65e4768`. The build reported existing Vite/Rollup annotation warnings and a 900-kB chunk warning; neither prevented build completion.

### 6.2 Browser simulation

Warm load:

- initial HTTP status: `200`;
- active/controlled service worker: verified;
- shell cache: `maternasense-shell-68f8f65e4768`;
- JavaScript, CSS, manifest, icons, and fonts were found in the shell cache.

Offline route results:

| Route | HTTP | Rendered heading/status |
|---|---:|---|
| `/` | 200 | Ward overview / Browser offline |
| `/patients` | 200 | Patient registry / Browser offline |
| `/labour-care-guide` | 200 | Labour Care Guide / Browser offline |
| `/alerts` | 200 | Alerts / Browser offline |
| `/handover` | 200 | Shift handover / Browser offline |
| `/signals` | 200 | Signal analysis / Browser offline |
| `/settings` | 200 | Settings & synchronisation / Browser offline |
| `/patients/stage36-synthetic` | 200 | Patient workspace |

Browser-online/backend-unavailable simulation:

- browser context remained online;
- API traffic was aborted;
- UI showed `Backend unavailable` and the backend-unavailable banner;
- no green backend-reachable status was shown.

Cache cleanup:

- all `maternasense-shell-*` caches were deleted in the browser test;
- the synthetic IndexedDB `outbox` row remained present.

This verifies cache cleanup isolation, not IndexedDB durability against browser eviction or power interruption.

### 6.3 Real browser offline verification

The Playwright Chromium test uses a real Chromium browser and browser offline-mode simulation. It is browser evidence, not a physical-network or physical-device test.

No real tablet, OS-level reboot, Wi-Fi disconnection, storage-device failure, UPS/power-cut, or physical storage exhaustion was performed.

### 6.4 Unverified behavior

- no physical LAN or internet disconnection;
- no tablet OS restart or browser-profile eviction;
- no real storage-quota exhaustion;
- no power interruption or disk-cache flush test;
- no multi-device cache behavior;
- no clinical operations or clinical-data validation;
- no change to synchronization or edge architecture.

## 7. Service-worker update and recovery assessment

**Verified:**

- activation cleanup uses old/new cache-name separation;
- failed update cache is deleted;
- old cache is not selected for deletion until activation of a replacement;
- `SKIP_WAITING` remains explicit and the UI asks for reload;
- IndexedDB is outside service-worker cache cleanup.

**Not physically verified:**

- update recovery across a real failing asset host;
- browser process crash during update installation;
- enterprise/browser-managed update rollback on tablet OS.

## 8. Modified files

### Source and configuration

- `frontend/sw-template.js`
- `frontend/public/manifest.webmanifest`
- `frontend/src/hooks/useConnection.tsx`
- `frontend/src/layouts/AppLayout.tsx`
- `frontend/src/utils/connectionStatus.ts` — new
- `frontend/package.json`

### Tests

- `frontend/tests/connectionStatus.test.ts` — new
- `frontend/tests/appShellSafety.test.ts` — new
- `frontend/tests/appShellRoutes.test.ts` — new

### Generated build output

- `frontend/dist/sw.js`
- `frontend/dist/index.html`
- hashed `frontend/dist/assets/*` files

No backend source, clinical database schema, Docker configuration, deployment configuration, manuscript, Stage34/35/35A report, or existing test was modified.

## 9. Evidence directory

Evidence is under:

- `research/stage36_offline_shell_evidence/`

Contents include the browser test script, JSON result, and screenshots for route and status verification.

## 10. Scope exclusions

Stage36 did not implement:

- staff authentication or RBAC;
- device registration;
- patient identity changes;
- clinical observation synchronization changes;
- multi-tablet synchronization;
- database schemas or migrations;
- backup/restore;
- CTG processing;
- OCR/speech;
- predictive AI;
- production deployment changes.

## 11. Preservation verification

Recalculated protected hashes:

| Asset | SHA-256 | Result |
|---|---|---|
| Verified release ZIP | `F4A541351B423B9A77F1AEA19346A268C48BD67E6664A0C6C022DD3BD7FDE01A` | MATCH |
| `RELEASE_MANIFEST.md` | `BE317E23A0BD00973A482B8D383B0E90CBCD12EE34C12D710DD4916EDD2BDB6E` | MATCH |
| Stage20 database | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | MATCH |
| Stage22 database backup | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | MATCH |

No protected incident database was opened or changed. No seed script or migration was run. No screenshot, ZIP, manifest, existing evidence file, or Stage34/35/35A report was overwritten. No Git add, commit, reset, clean, rebase, or push was performed.

## 12. Final readiness verdict

**`OFFLINE SHELL VERIFIED WITH LIMITATIONS`**

The offline application shell is verified for the supported static routes in a warm, production-built Chromium browser simulation. The cache and status implementation are improved and safe from API-cache leakage and shell-cleanup loss of IndexedDB. Real tablet, power-loss, physical network, and storage-exhaustion behavior remains unverified and outside this stage.

## 13. Runtime validation verdict

```text
environment:
  docker: UNAVAILABLE — Docker command/daemon unavailable in this environment
  node: AVAILABLE — v24.8.0
  playwright: AVAILABLE — Chromium-based Playwright browser verification passed
  infra-tier: SKIPPED — no Docker/Container tier required for frontend shell validation
  browser-tier: PRIMARY(Chromium Playwright) — production preview, warm cache, offline routes
startup: PASS — Vite production preview returned HTTP 200
integration: PASS — 71 frontend unit tests, exit code 0
browser-e2e: PASS — 7 static routes, patient-detail route, offline and backend-unavailable states
overall: PASS — with documented physical-device/physical-network limitations
```
