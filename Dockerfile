# Single image: builds the React PWA, then serves it from the FastAPI backend (same origin, so the
# service worker, relative /api calls and offline behaviour match the configuration verified in e2e/).
FROM node:22-alpine AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
COPY --from=web /web/dist /app/frontend_dist
RUN useradd --system --create-home maternasense && mkdir -p /data && chown maternasense /data
USER maternasense
# The database lives on a volume, under a NON-legacy file name. Never point this at an incident database.
ENV APP_ENV=demo \
    DATABASE_URL=sqlite:////data/maternasense_demo.db \
    UPLOAD_DIR=/data/uploads/signals \
    FRONTEND_DIST=/app/frontend_dist
VOLUME /data
EXPOSE 8000
# seed.py is idempotent and NON-destructive: it only seeds a database that has no patients.
CMD ["sh", "-c", "python seed.py && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
