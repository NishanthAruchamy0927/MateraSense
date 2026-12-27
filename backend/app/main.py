import uuid
import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.agent_routes import router as agent_router
from app.api.routers import public_router, router as api_router
from app.api.system_routes import router as system_router
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.schema_migrations import upgrade_schema
from app.services.alert_engine import check_and_sync_overdue_alerts

logger = logging.getLogger("maternasense")


async def _overdue_sweeper(interval_seconds: int) -> None:
    """Background evaluation of overdue observations (replaces side effects inside GET handlers)."""
    while True:
        await asyncio.sleep(interval_seconds)
        try:
            def _run() -> None:
                db = SessionLocal()
                try:
                    check_and_sync_overdue_alerts(db)
                finally:
                    db.close()

            await asyncio.to_thread(_run)
        except Exception:  # never let the sweeper die
            logger.exception("Overdue sweep failed")


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.warning("MaternaSense database: %s", settings.DATABASE_URL)
    Base.metadata.create_all(bind=engine)  # creates missing tables only; never alters or drops
    added = upgrade_schema(engine)  # additive ALTER TABLE ADD COLUMN only; idempotent
    if added:
        logger.warning("schema upgraded with additive columns: %s", added)
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    task = None
    if settings.OVERDUE_SWEEP_SECONDS > 0:
        task = asyncio.create_task(_overdue_sweeper(settings.OVERDUE_SWEEP_SECONDS))
    try:
        yield
    finally:
        if task:
            task.cancel()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "AI-Assisted Labour Monitoring and Early Warning - research prototype. "
        "Not a medical device. Not for clinical decision-making."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Actor"],
    expose_headers=["X-Total-Count", "X-Operation-Id"],
)


@app.middleware("http")
async def request_size_limit(request: Request, call_next):
    """Reject oversized bodies early using the declared Content-Length (JSON: 2 MiB; uploads: MAX_UPLOAD_BYTES + 64 KiB).
    Limitation: a chunked request without Content-Length is not caught here; put a reverse-proxy limit in front for deployments."""
    declared = request.headers.get("content-length")
    if declared and declared.isdigit():
        is_upload = request.url.path.endswith("/signals/upload")
        limit = settings.MAX_UPLOAD_BYTES + 64 * 1024 if is_upload else 2 * 1024 * 1024
        if int(declared) > limit:
            return JSONResponse(status_code=413, content={"detail": "Request body too large."})
    return await call_next(request)


@app.middleware("http")
async def operation_id_middleware(request: Request, call_next):
    """Give every request an operation id that audit rows reference (returned as X-Operation-Id)."""
    request.state.operation_id = uuid.uuid4().hex
    response = await call_next(request)
    response.headers["X-Operation-Id"] = request.state.operation_id
    return response


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()")
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    headers = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "no-referrer",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
    }
    if request.url.path.startswith("/api/"):
        headers["Cache-Control"] = "no-store"
    return JSONResponse(status_code=500, content={"detail": "Internal server error."}, headers=headers)


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = [
        {"loc": error.get("loc", []), "msg": error.get("msg", "Invalid request."), "type": error.get("type", "value_error")}
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})


app.include_router(public_router, prefix=settings.API_V1_PREFIX)
app.include_router(api_router, prefix=settings.API_V1_PREFIX)
app.include_router(system_router, prefix=settings.API_V1_PREFIX)
app.include_router(agent_router, prefix=settings.API_V1_PREFIX)


@app.get("/api", include_in_schema=False)
def api_root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "api_prefix": settings.API_V1_PREFIX,
        "disclaimer": "Research prototype - not for clinical decision-making.",
    }


# ---- optional single-origin hosting of the built frontend (frontend/dist) -------------------
_dist = settings.frontend_dist_path
if _dist is not None:
    _dist_root = _dist.resolve()
    if (_dist_root / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=_dist_root / "assets"), name="assets")

    @app.api_route("/{full_path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def spa(full_path: str):
        if full_path.startswith(("api/", "docs", "openapi.json", "redoc")):
            return JSONResponse(status_code=404, content={"detail": "Not found."})
        candidate = (_dist_root / full_path).resolve()
        if full_path and candidate.is_file() and candidate.parent == _dist_root:
            headers = {"Cache-Control": "no-cache"} if candidate.name in ("sw.js", "index.html", "manifest.webmanifest") else {}
            return FileResponse(candidate, headers=headers)
        return FileResponse(_dist_root / "index.html", headers={"Cache-Control": "no-cache"})
else:

    @app.get("/", include_in_schema=False)
    def root():
        return {
            "name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "docs": "/docs",
            "api_prefix": settings.API_V1_PREFIX,
            "note": "Frontend build not found. Run `npm run build` in ./frontend or use the Vite dev server.",
            "disclaimer": "Research prototype - not for clinical decision-making.",
        }
