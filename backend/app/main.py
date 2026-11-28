"""
AEROFILE Backend — FastAPI Application Entry Point
Creator: Aerone Carl P. Peñol
Simplifying Every Format.
"""
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.routers import upload, merge, convert, pdf_tools, preview, export, tools
from app.utils.exceptions import UnifileException
from app.services.file_service import cleanup_expired_sessions


# ─── Lifespan: background cleanup task ────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: begin periodic cleanup
    task = asyncio.create_task(_cleanup_loop())
    yield
    # Shutdown
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


async def _cleanup_loop():
    """Runs every 10 minutes and removes expired sessions."""
    while True:
        await asyncio.sleep(600)
        try:
            removed = await cleanup_expired_sessions()
            if removed:
                print(f"[AEROFILE] Cleaned up {removed} expired session(s).")
        except Exception as e:
            print(f"[AEROFILE] Cleanup error: {e}")


# ─── App instance ──────────────────────────────────────────────────────────────

app = FastAPI(
    title="AEROFILE API",
    description=(
        "**AEROFILE — Simplifying Every Format.**\n\n"
        "Universal file management and conversion platform.\n\n"
        f"Creator: {settings.APP_CREATOR}  \n"
        "Tagline: Simplifying Every Format."
    ),
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─── CORS ─────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Global error handler ─────────────────────────────────────────────────────

@app.exception_handler(UnifileException)
async def unifile_exception_handler(request: Request, exc: UnifileException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.message, "code": exc.status_code},
    )

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": "An unexpected error occurred.", "detail": str(exc), "code": 500},
    )

# ─── Routers ──────────────────────────────────────────────────────────────────

app.include_router(upload.router)
app.include_router(merge.router)
app.include_router(convert.router)
app.include_router(pdf_tools.router)
app.include_router(preview.router)
app.include_router(export.router)
app.include_router(tools.router)

# ─── Health check ─────────────────────────────────────────────────────────────

@app.get("/", tags=["health"])
async def root():
    return {
        "app": "AEROFILE",
        "version": settings.APP_VERSION,
        "creator": settings.APP_CREATOR,
        "tagline": "Simplifying Every Format.",
        "status": "running",
        "docs": "/docs",
    }

@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok"}
