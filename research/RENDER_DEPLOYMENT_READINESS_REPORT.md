# MaternaSense AI — Render Deployment Readiness Audit

**Audit date:** 2026-12-14  
**Project root:** `C:\Users\samik\Downloads\MaternaSense_AI_Research_Release\MaternaSense_AI_Research_Release`  
**Final status:** `DEPLOYMENT BLOCKED BY SECURITY ISSUES`

## 1. Final status

This project is **not ready for unrestricted public deployment**. The primary blocker is that `API_ACCESS_TOKEN` is optional and the application becomes publicly writable when it is unset. The current default configuration has no authentication, no per-user authorization, and no application-level rate limiting.

The backend can be started locally and the frontend build succeeds, but one or more deployment-critical corrections are still required:

1. Set a strong `API_ACCESS_TOKEN` and require it for every interactive demo route, or replace it with a real authenticated demonstration mode.
2. Correct the production start command and `PORT` handling.
3. Decide on and configure one persistent database architecture; do not use ephemeral storage for important records.
4. If using SQLite on Render, add a persistent disk, use a single Web Service instance, and configure `DATABASE_URL` plus `UPLOAD_DIR` to point there.
5. If using Render Postgres, add a PostgreSQL driver and validate PostgreSQL-specific SQLAlchemy/schema behavior before deployment.

The final status is based on verified source inspection and safe local validation, not on a successful public deployment.

## 2. Actual project architecture and relevant file paths

- Backend entry point: `backend/app/main.py`
- Backend settings: `backend/app/core/config.py`
- Database engine and sessions: `backend/app/core/database.py`
- Protected-database guard: `backend/app/core/db_guard.py`
- Optional shared-token access control: `backend/app/core/security.py`
- API routers: `backend/app/api/routers.py`
- Health/system/sync routes: `backend/app/api/system_routes.py`
- Synthetic demo seeding: `backend/seed.py`
- Upload validation: `backend/app/services/signal_service.py`
- Backend dependencies: `backend/requirements.txt`
- Frontend entry and API service: `frontend/src/main.tsx`, `frontend/src/services/api.ts`
- Frontend configuration: `frontend/vite.config.ts`
- Vite environment template: `.env.example`
- Service worker template: `frontend/sw-template.js`
- PWA manifest/icon assets: `frontend/public/`
- Docker combined-hosting configuration: `Dockerfile`
- Docker Compose local configuration: `docker-compose.yml`
- Existing Render Blueprint: no `render.yaml` or equivalent file was found

The application is a FastAPI and SQLAlchemy backend with a React 18/TypeScript/Vite frontend. The Dockerfile builds the frontend and serves it through FastAPI from `frontend_dist` when present.

## 3. Backend readiness

| Item | Status | Evidence |
|---|---|---|
| FastAPI entry point | **VERIFIED** | `backend/app/main.py` creates `app = FastAPI(...)`, configures lifespan, middleware, routers, and SPA/static-file fallback. |
| Uvicorn `0.0.0.0` support | **VERIFIED** | Uvicorn can be given `--host 0.0.0.0`; this was verified with an isolated local startup on another host/port. Existing Docker/E2E commands use host binding, but the Docker start command does not include Render `PORT`. |
| Render `PORT` environment variable | **BLOCKED** | No application code or existing start command reads `PORT`. The Dockerfile and Docker Compose use fixed port 8000, and the Docker start command is `uvicorn ... --port 8000`. |
| Reproducible dependencies | **PARTIALLY VERIFIED** | `backend/requirements.txt` pins direct packages, and `pip check` reported no broken requirements. It does not provide a lock for transitive dependencies. A PostgreSQL driver is absent. |
| Health endpoint | **VERIFIED** | Public `GET /api/v1/health` returns database connectivity and patient count. An isolated local call returned HTTP 200 with `status: ok`. |
| Localhost-only assumptions | **VERIFIED** | The backend defaults to same-origin frontend serving or explicit CORS origins. Development localhost values are confined to defaults/configuration and Vite dev server settings. Production must replace CORS values. |
| Debug/reload mode | **VERIFIED** | No FastAPI debug or reload mode is enabled in the application or Docker start command. Render should not use `--reload`. |
| Startup reseeding | **BLOCKED** | The Dockerfile runs `python seed.py` in its container start command every time it starts. The seed function itself is idempotent and refuses existing-patient databases, but it is still unnecessary startup automation and is not a safe production readiness pattern. Remove it from the production start command. |
| Secret/error handling | **VERIFIED** | A global exception handler returns `{"detail":"Internal server error."}` and logs full exceptions server-side. The shared token is not echoed in test bodies. |
| Database session management | **VERIFIED** | `get_db()` opens a SQLAlchemy session and closes it in `finally`. SQLite uses `check_same_thread=False`, foreign keys enabled, and WAL mode. |

**Current Docker production start command is not suitable for Render:**

`python seed.py && uvicorn app.main:app --host 0.0.0.0 --port 8000`

**Recommended corrected production start command for a native Linux Render Web Service:**

`cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT`

**Recommended Docker start command on Linux if this repository's Dockerfile is used:**

`python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}`

Do not run `seed.py` automatically in production. Initialize a fresh synthetic-only database once through an isolated deployment command or by invoking a documented, non-destructive seed endpoint during controlled setup; never run destructive reset against deployment data.

## 4. Frontend readiness

| Item | Status | Evidence |
|---|---|---|
| Production build | **VERIFIED** | `npm run build` completed successfully: TypeScript compiled and Vite emitted `frontend/dist`. The build reported only dependency chunk warnings and a Zod/Rollup annotation warning. |
| API URL configuration | **VERIFIED** | `frontend/src/services/api.ts` defaults to same-origin `/api/v1`; `VITE_API_BASE_URL` overrides it for split hosting. |
| Production localhost API calls | **VERIFIED** | The production bundle contained `/api/v1` but no `http://localhost` or `http://127.0.0.1` API URL. |
| SPA direct refresh | **VERIFIED** | FastAPI serves `index.html` for unmatched GET routes and has an `/assets` mount. An isolated `GET /signals` returned HTTP 200 and the built SPA document. |
| Service-worker production paths | **VERIFIED** | Vite generated `dist/sw.js`; the precache includes `/`, build assets, icons, `index.html`, and `manifest.webmanifest`. Navigation caching serves `/index.html`. |
| Sensitive/stale API caching | **VERIFIED** | The service worker excludes `/api/`, `/docs`, and `/openapi.json` from HTTP caching. API responses are stored separately in IndexedDB through the application's offline cache. The cache should be treated as an advisory, stale last-known copy. |
| Vite environment variables | **PARTIALLY VERIFIED** | `VITE_API_BASE_URL` is read correctly at build time. No Render-specific value was configured or invented. A split deployment must set it to the deployed HTTPS backend URL before building. |
| HTTPS cross-origin communication | **NOT VERIFIED** | HTTPS behavior is not verified until an HTTPS backend/Frontend deployment exists. CORS must include the exact static-site origin and use no wildcard for credentials. |

## 5. Database and persistent-storage assessment

| Item | Status | Evidence and recommendation |
|---|---|---|
| SQLite support | **VERIFIED** | SQLAlchemy creates the SQLite file, parent directory, foreign-key pragma, and WAL mode. The database guard fails closed for protected filenames, incident-evidence paths, and the incident fingerprint. |
| Persistent upload storage | **BLOCKED** | Uploads default to `backend/data/demo/uploads/signals` and may be lost on ephemeral filesystem deployments. Set `UPLOAD_DIR` to a persistent-disk path for a single SQLite instance. |
| SQLite plus persistent disk | **PARTIALLY VERIFIED** | This is the safest supported architecture for a controlled single-instance demo. Mount a Render persistent disk outside the project tree, for example `/var/data`, and set `DATABASE_URL=sqlite:////var/data/maternasense_render_demo.db` and `UPLOAD_DIR=/var/data/uploads/signals`. Render disk configuration and real mount behavior remain to be verified in a deployment environment. |
| Render Postgres | **BLOCKED** | `backend/requirements.txt` has no PostgreSQL driver. SQLAlchemy is configured for SQLite-specific pragmas and guard logic. `schema_migrations.py` also uses SQLite-style additive SQL and `CREATE INDEX IF NOT EXISTS`. PostgreSQL compatibility must be implemented and tested before choosing it. |
| Fresh synthetic-only dataset | **VERIFIED as available behavior** | `seed.py` labels records synthetic and refuses an existing-patient database by default. It must be run exactly once against a fresh database outside the project, never against Stage 20/22 or protected incident data. |
| Automatic reseeding | **BLOCKED** | Docker startup automatically calls `seed.py`. Although it is non-destructive, remove this behavior from the production start command. |
| Backup/recovery | **NOT VERIFIED** | No Render backup policy or restore procedure is implemented. SQLite requires disk snapshots/backups plus an upload-directory backup. A Postgres deployment would require managed backup configuration. |
| Ephemeral filesystem | **BLOCKED** | Render ephemeral storage must not hold the database or uploads. Treat any file stored outside the persistent disk as disposable. |

Do not copy local patient, incident, experiment, or Stage 20/22 data into the deployment. The seed is deterministic synthetic demonstration data only. If a fresh database is seeded at deploy time, verify the synthetic identifier and `is_synthetic` markers after startup.

## 6. Security findings

| Finding | Status | Severity and evidence |
|---|---|---|
| Public writes with no token | **VERIFIED** | `API_ACCESS_TOKEN` defaults to `None`; all normal API routes return without authentication when it is unset. This includes patient/observation/alert/handover/signal/settings/sync/export routes. An isolated local API call with no token reached protected patient data. |
| Shared-token access control | **VERIFIED** | If `API_ACCESS_TOKEN` is set, every router route except public `/health` requires a bearer token. It is shared-token access, not user authentication or authorization. |
| No user accounts or roles | **VERIFIED** | The UI explicitly states operator name is self-declared and audit actors are not authenticated. It provides no user identity, roles, per-user permissions, or object ownership. |
| CORS restrictions | **VERIFIED** | `CORSMiddleware` has an explicit origin list and explicit methods/headers. An isolated preflight request with `https://example.invalid` was rejected with HTTP 400. Defaults include localhost and local production origins, which must be replaced for Render. |
| Secret management | **PARTIALLY VERIFIED** | `API_ACCESS_TOKEN` can be set as an environment variable and is not committed in `.env.example`. Render secret configuration and a token rotation procedure remain to be configured by the operator. |
| Request validation | **VERIFIED** | Pydantic request schemas validate API payloads. JSON bodies are limited to 2 MiB and uploads are limited to 10 MiB by middleware/configuration. |
| File upload validation | **VERIFIED** | Upload validation inspects PNG/JPEG/WebP magic bytes or validates SVG XML. Malicious SVG constructs, entities, external resources, scripts, and malformed images are rejected. The stored server-generated name is not derived from the client name. |
| Size limits | **VERIFIED** | The backend reads at most 10 MiB plus one byte and middleware rejects oversized declared requests. A reverse-proxy body limit is still recommended for chunked requests. |
| Rate limiting | **VERIFIED absent** | No SlowAPI or equivalent dependency/middleware is present. The repository includes a probe script that reports no 429 responses under 400 requests. Add provider or application rate limiting before public access. |
| Database access controls | **PARTIALLY VERIFIED** | SQLAlchemy parameterized queries and protected-database guards are verified, with foreign keys enabled. There is no network/database policy at the application-user level. |
| Error handling | **VERIFIED** | Generic unhandled exceptions are sanitized. File and validation errors return safe detail messages. |
| Administrative endpoint exposure | **VERIFIED** | `/settings/reset`, `/settings/demo-data/initialize`, `/monitoring/sweep`, `/export`, and `/system/info` are in the normal protected router only if a token is enabled. `/health` is intentionally public. `/docs` and `/openapi.json` are outside the token router and publicly accessible by default. |
| Sensitive information in logs/API responses | **PARTIALLY VERIFIED** | The startup log logs `settings.DATABASE_URL`; this should be reviewed to avoid credentials if a PostgreSQL URL is used. System info exposes database file name and counts only to protected routes when token protection is enabled. |

## 7. Authentication and authorization limitations

**BLOCKED for unrestricted interactive public access.** The application has no user accounts or role-based authorization. The optional shared bearer token can protect the demo for evaluators but is not suitable for personal accounts or multi-tenant use. It is a controlled demonstration mechanism, not secure end-user authentication.

For a controlled public demo, use one of these architectures:

1. **Recommended:** set `API_ACCESS_TOKEN` to a secret and distribute it only to authorized evaluators through a secure channel. Leave `X-Actor` self-declared and label it as a demonstration operator name.
2. **Safer read-only public view:** build a read-only frontend/API mode and do not expose interactive write endpoints publicly.
3. **Production-like access:** add real identity-provider authentication, server-side authorization, session management, role checks, CSRF protection where applicable, and audit actor identity.

Do not assume that hiding FastAPI docs prevents write access. All interactive API routes must remain protected independently.

## 8. Service-worker and offline compatibility

| Item | Status | Evidence |
|---|---|---|
| Registration and app-shell precache | **VERIFIED** | `frontend/src/main.tsx` registration and Vite-generated service worker are present. A production build contains `sw.js`. |
| Offline routes | **VERIFIED in earlier controlled testing** | Earlier Stage 31 evidence established selected cached-route navigation in Chromium browser emulation. This is browser evidence only. |
| API caching | **VERIFIED** | `/api/` responses are intentionally excluded from the HTTP Cache Storage strategy. |
| IndexedDB last-known data | **VERIFIED** | `offlineCache.ts` stores last-known API responses in IndexedDB; it is advisory and stale data must be identified in the UI. |
| Queue and synchronization | **VERIFIED for selected synthetic workflows** | `outbox.ts` and `sync.ts` implement supported operation queueing and sync. It is not a general guarantee under storage exhaustion, power loss, multi-tab, or multi-device scenarios. |
| HTTPS deployment | **NOT VERIFIED** | Service-worker behavior on Render HTTPS cannot be verified until the deployed URL exists. |

The service worker is compatible with an HTTPS single-origin or static-site-plus-backend design. The exact origin must be consistent with `VITE_API_BASE_URL` and CORS.

## 9. Exact Render configuration prepared

No code/configuration file was created or modified for Render. No `render.yaml` should be committed until the persistent-disk/SQLite versus Postgres decision and authentication mode are fixed.

### Option A — Recommended for the controlled demo: single-origin Docker Web Service

- Service type: Render Web Service
- Runtime: Docker
- Dockerfile: repository root `Dockerfile`
- Required before deployment: update Dockerfile start command to read `PORT` and remove automatic `seed.py`
- Health check path: `/api/v1/health`
- Instance count: 1
- Persistent disk mount path: `/var/data`
- Disk: required if SQLite and uploads must survive restarts
- Database: a new fresh file at `/var/data/maternasense_render_demo.db`
- Upload directory: `/var/data/uploads/signals`
- Frontend: built during Docker image creation and served by FastAPI
- CORS: exact same-origin value, no external frontend origin required
- `VITE_API_BASE_URL`: leave unset or set `/api/v1` at build time
- Authentication: set `API_ACCESS_TOKEN` to a strong Render secret

### Option B — Separate frontend Static Site and backend Web Service

- Backend service: Docker or native Python Web Service
- Backend health path: `/api/v1/health`
- Backend start command: `cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Frontend build command: `cd frontend && npm ci && npm run build`
- Frontend publish directory: `frontend/dist`
- Frontend environment: `VITE_API_BASE_URL=https://<render-backend-host>/api/v1`
- Backend CORS: exact frontend static-site origin, for example `https://<render-static-site>.onrender.com`
- Do not use wildcard CORS origins

Because no deployed Render hostnames exist, this audit does not invent them.

## 10. Required environment variables and purposes

| Variable | Required | Purpose | Deployment value guidance |
|---|---|---|---|
| `PORT` | Render provides | Uvicorn listening port | Do not hardcode a fixed port in the production start command. |
| `APP_ENV` | Recommended | Environment label | `demo` for this controlled demonstration. |
| `DATABASE_URL` | Required | SQLAlchemy database connection | Fresh SQLite persistent-disk URL or future PostgreSQL URL. Never Stage 20/22 or incident data. |
| `UPLOAD_DIR` | Required for uploads | Server-side image storage | Fresh persistent-disk directory for SQLite; object storage migration is needed for durable multi-instance uploads. |
| `API_ACCESS_TOKEN` | **Required for public demo** | Shared bearer-token gate | Store in Render as a secret; distribute separately to evaluators. |
| `CORS_ORIGINS` | Required for split hosting | Allowed browser origins | Exact HTTPS static-site origin(s); same-origin mode needs no external origin. |
| `FRONTEND_DIST` | Docker/single-origin only | Frontend build directory | `/app/frontend_dist` in the Dockerfile. |
| `VITE_API_BASE_URL` | Split hosting only | Frontend API URL | Exact HTTPS backend `/api/v1` URL, set at frontend build time. |
| `OVERDUE_SWEEP_SECONDS` | Optional | Background overdue-alert sweep | `60` or a deliberate controlled value. |
| `OVERDUE_ACTIVE_MINUTES` | Optional | Demo threshold | Existing value 30 is demonstration configuration, not clinical guidance. |
| `OVERDUE_LATENT_MINUTES` | Optional | Demo threshold | Existing value 60 is demonstration configuration, not clinical guidance. |
| `MAX_UPLOAD_BYTES` | Optional | Upload limit | Default 10 MiB. |

Do not commit real tokens or credentials.

## 11. Build and start commands

**Backend dependency install:** `cd backend && python -m pip install -r requirements.txt`

**Frontend dependency install:** `cd frontend && npm ci`

**Frontend build:** `cd frontend && npm run build`

**Frontend static publish directory:** `frontend/dist`

**Backend local startup:** `cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT`

**Docker build:** `docker build -t maternasense-render .` — Docker daemon was unavailable in this audit environment, so this was not executed.

**Docker runtime correction required:** replace fixed `8000` and startup seeding with Render `PORT` plus an isolated database initialization procedure.

## 12. Health-check configuration

- Health-check path: `/api/v1/health`
- Expected status: HTTP 200
- Expected fields: `status=ok`, `database_connected=true`, `prototype_notice`
- The public health route intentionally bypasses `API_ACCESS_TOKEN`
- Configure readiness timeout/retries in the Render dashboard according to its startup time
- Do not use `/docs`, `/openapi.json`, or `/api/v1/system/info` as the health probe

## 13. Deployment blockers and recommended fixes

### Critical blockers

1. **No authentication for public writes.** Set `API_ACCESS_TOKEN` before exposure or implement real identity/authorization.
2. **No rate limiting.** Add application/provider rate limiting before public access.
3. **Docker start command ignores Render `PORT`.** Read `${PORT:-8000}` or `$PORT` in the start command.
4. **Docker startup seeds the database.** Remove automatic seeding and initialize a fresh synthetic database by a controlled, idempotent procedure.
5. **Database/persistent storage not deployment-selected.** Use a persistent disk plus SQLite for a one-instance demo, or implement and test Postgres support.

### Technical corrections

1. Add an explicit CORS production value for the Static Site origin or retain same-origin serving.
2. Add a PostgreSQL driver and PostgreSQL migration behavior if Render Postgres is selected.
3. Decide whether `/docs` and `/openapi.json` are public and disable or protect them in production if API documentation is not required.
4. Add a provider-independent upload storage abstraction if scaling beyond one instance becomes necessary.
5. Recalculate and document a Render backup/restore procedure for database and uploads.
6. Add deployment-specific startup validation that refuses real, protected, or legacy database paths.

## 14. Test results and validation evidence

| Test | Result | Evidence |
|---|---|---|
| Backend dependency check | **PASS** | `python -m pip check`: no broken requirements. |
| Backend test suite | **PASS** | `183 passed, 1 warning`; isolated test fixture used temporary data. |
| Frontend production build | **PASS** | `npm run build`: TypeScript and Vite build completed. |
| Backend isolated startup | **PASS** | Fresh disposable SQLite database under `%LOCALAPPDATA%\MaternaSense\render-audit-20261214T2236`; synthetic seed completed. |
| Health endpoint | **PASS** | `GET /api/v1/health` returned HTTP 200 and `status=ok`. |
| SPA direct refresh route | **PASS** | `GET /signals` returned HTTP 200 and the built `index.html`. |
| Public API without token | **PASS — security blocker** | `GET /api/v1/patients` returned HTTP 200 without credentials. |
| CORS external-origin preflight | **PASS — rejection correct** | `https://example.invalid` received HTTP 400 instead of an allowed CORS origin. |
| Docker daemon/build | **NOT VERIFIED** | Docker command was unavailable; no Docker image build or Docker Compose test was performed. |
| Render HTTPS/hostname behavior | **NOT VERIFIED** | No Render resource or deployment was created. |
| Live Postgres migration | **NOT VERIFIED** | PostgreSQL support is not implemented in dependencies or migration logic. |
| Live rate-limit test | **NOT VERIFIED as a deployed environment** | Repository source and probe script confirm no application rate limiter; no public traffic test was run. |

No tests or experiments were run against protected databases or real patient data.

## 15. Exact files created or modified

**Created by this audit:**

- `research/RENDER_DEPLOYMENT_READINESS_REPORT.md`

**Application/configuration files modified by this audit:** none.

**Validation side effect:** the frontend production build rewrote existing generated files under `frontend/dist/`, including `dist/sw.js` and hashed Vite assets. No frontend source or backend source was edited.

**No Render Blueprint, environment file, secret, Dockerfile, Git file, test, or database file was created in the project.**

## 16. Preservation verification

The following protected and release hashes matched their supplied/recorded values:

| Asset | SHA-256 | Result |
|---|---|---|
| Verified release ZIP | `F4A541351B423B9A77F1AEA19346A268C48BD67E6664A0C6C022DD3BD7FDE01A` | MATCH |
| `RELEASE_MANIFEST.md` | `BE317E23A0BD00973A482B8D383B0E90CBCD12EE34C12D710DD4916EDD2BDB6E` | MATCH |
| Stage 20 database | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | MATCH |
| Stage 22 backup | `E3BA06536F7DBBA337DEE3C1C5F01B43660CE276ABB54C5CEE2D5DEFC5B970AA` | MATCH |

No release ZIP or manifest was modified. No Stage 20/22 or protected incident database was used for startup testing. The isolated database was created under `%LOCALAPPDATA%\MaternaSense\render-audit-20261214T2236` and contained synthetic data only.

## 17. Recommended deployment architecture

**Recommended immediate architecture:**

- One Render Docker Web Service.
- One Render persistent disk mounted under `/var/data`.
- Fresh SQLite database at `/var/data/maternasense_render_demo.db`.
- Fresh synthetic uploads at `/var/data/uploads/signals`.
- FastAPI serving the built React SPA from the same origin.
- `API_ACCESS_TOKEN` set as a Render secret for controlled evaluator access.
- `/api/v1/health` as the health check.
- One instance only.
- Provider or application rate limiting enabled.
- `/docs` and `/openapi.json` disabled or protected if API documentation is not needed publicly.
- Regular SQLite/upload backup and restore verification.

This architecture is suitable for a stable synthetic-data demonstration, but it remains blocked until authentication, startup/Port, persistent storage, and public write controls are corrected.

Do not select Render Postgres until PostgreSQL driver and schema compatibility are added and tested.

## 18. Step-by-step instructions for eventual manual Render deployment

1. Correct the Dockerfile or native Web Service start command to use the Render `PORT` variable and remove `python seed.py` from startup.
2. Set `API_ACCESS_TOKEN` as a Render Secret and verify a test request without the token receives 401 while the health endpoint remains 200.
3. Create a new persistent disk in Render and note its mount path.
4. Configure `APP_ENV=demo`, `DATABASE_URL=sqlite:////var/data/maternasense_render_demo.db`, `UPLOAD_DIR=/var/data/uploads/signals`, and `OVERDUE_SWEEP_SECONDS=60`.
5. Deploy only the fresh database image; do not upload or copy a local database.
6. Run `seed.py` once against the fresh deployment database using the documented non-destructive CLI procedure, if a demo dataset is desired. Confirm every record is synthetic and no protected fingerprint is present.
7. Configure `/api/v1/health` as the Render health check.
8. Deploy the Docker Web Service with exactly one instance.
9. Test direct SPA routes such as `/signals` and `/settings` through HTTPS.
10. Test service-worker registration and clear app-cache behavior on HTTPS.
11. Test all API writes with the bearer token and verify unauthenticated writes receive 401.
12. Test file upload validation using PNG/JPEG/WebP/SVG and an invalid text-named file.
13. Verify database and upload persistence after a controlled restart.
14. Verify backup and restore using only synthetic data.
15. Add IP/provider rate limiting or application rate limiting before publishing the URL.
16. Publish the URL only to the intended evaluators and do not present the system as clinically validated.
17. Roll back to the previous successful image/revision if startup, health checks, persistence, or authentication fails.
