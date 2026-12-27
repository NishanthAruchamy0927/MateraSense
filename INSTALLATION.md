# Clean-Environment Setup

## Tested environment and scope

The recorded clean installation used Linux, Python 3.12.3, Node.js 22.x, npm 10.9.9, and Chromium 158. Windows, Python 3.11, and other browser/platform combinations were not validated by that record. This document describes setup; it does not imply that commands were rerun during the Stage 27 documentation update.

Use a fresh checkout or disposable copy of the exact source snapshot you intend to examine. Do not install dependencies or build into the immutable release ZIP, protected evidence, or preserved working evidence. For experiments, follow [`EXPERIMENT_REPRODUCTION.md`](EXPERIMENT_REPRODUCTION.md) first: those scripts overwrite fixed result, analysis, and figure paths.

## Backend environment

From the repository root in the disposable workspace:

```sh
python3 --version
python3 -m venv .venv
./.venv/bin/python -m pip install -r backend/requirements.txt
./.venv/bin/python -m pip freeze > environment-backend-freeze.txt
```

The requirements file pins the application/test dependencies. The experiment-only tools listed in `EXPERIMENT_REPRODUCTION.md` do not have a dedicated lockfile; record their resolved versions using `pip freeze` rather than assuming versions.

## Frontend environment

```sh
node --version
npm --version
cd frontend
npm ci
npm test
npx tsc -b
npm run build
cd ..
```

`npm ci` uses `frontend/package-lock.json`. The build writes to `frontend/dist` inside the disposable workspace. The previously recorded regression result was 56 frontend tests, TypeScript validation, and production build passed; these checks were not rerun for Stage 27.

The previously recorded backend result was 183 tests passed. To rerun within the disposable workspace:

```sh
cd backend
../.venv/bin/python -m pytest -q
cd ..
```

## Disposable synthetic demo

The application startup can migrate the configured database schema. Never point it at Stage 20, Stage 22, incident evidence, or any database containing data that must be preserved. Use a newly generated path outside the repository. This example creates a unique directory and fails if its final path already exists:

```sh
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$(python3 -c 'import uuid; print(uuid.uuid4().hex)')"
DEMO_ROOT="${XDG_STATE_HOME:-$HOME/.local/state}/maternasense/demo/$RUN_ID"
mkdir -p "$(dirname "$DEMO_ROOT")"
mkdir "$DEMO_ROOT"
export DATABASE_URL="sqlite:///$DEMO_ROOT/demo.db"
export UPLOAD_DIR="$DEMO_ROOT/uploads"
export FRONTEND_DIST="$PWD/frontend/dist"
cd backend
../.venv/bin/python seed.py
../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. The seed data are synthetic. Stop the server with Ctrl+C. Keep the run directory if its data are evidence; do not reuse it for another run.

## Ward assistant (optional, Google Gemini)

1. Create a key at https://aistudio.google.com/apikey.
2. Create `backend/.env` containing one line: `GEMINI_API_KEY=your_key_here`. The file is git-ignored. Never put the key in `.env.example` or in the frontend.
3. Start (or restart) the backend from the `backend` directory, then open the app and choose **Ask the ward**.

`GEMINI_MODEL` is optional and defaults to `gemini-helium`. Without a key the assistant is off and nothing is sent to Google. See `documentation/SECURITY_AND_PRIVACY.md` for what is sent.

## Browser E2E

The Stage 24 workflow used the current test-only `e2e/e2e_workflow.py` and recorded 54/54 checks passed with exit code 0. The earlier 47/47 value in historical documents refers to an earlier workflow and is not the Stage 24 result. A future count depends on the exact script version.

After building the frontend, install Playwright and its Chromium build in the disposable workspace:

```sh
./.venv/bin/python -m pip install playwright
./.venv/bin/python -m playwright install chromium
```

These browser-tool versions are not pinned by the backend requirements; record their resolved versions and use the recorded Chromium executable. Then run from the workspace root with new, non-existing output paths:

```sh
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$(python3 -c 'import uuid; print(uuid.uuid4().hex)')"
E2E_ROOT="${XDG_STATE_HOME:-$HOME/.local/state}/maternasense/e2e/$RUN_ID"
mkdir -p "$(dirname "$E2E_ROOT")"
mkdir "$E2E_ROOT"
E2E_DATA_DIR="$E2E_ROOT/data" \
E2E_SCREENSHOTS_DIR="$E2E_ROOT/screenshots" \
PYTHON="$PWD/.venv/bin/python" \
./.venv/bin/python e2e/e2e_workflow.py
```

The harness refuses an existing E2E database and a non-empty screenshot directory. Do not set either path to a prior evidence directory. `CHROMIUM_PATH` may be set to a compatible, already-installed Chromium executable when auto-detection is unsuitable. Preserve the command output, exit code, browser errors, and screenshots as a distinct run record. Do not interpret E2E success as clinical, safety, or deployment validation.

## Research experiments

Do not run experiments from the repository root. They write to fixed filenames under `experiments/raw_results/`; analysis scripts overwrite summaries and `research/figures/`. Use the separate-copy workflow and command list in [`EXPERIMENT_REPRODUCTION.md`](EXPERIMENT_REPRODUCTION.md). No experiment was run for this documentation update.
