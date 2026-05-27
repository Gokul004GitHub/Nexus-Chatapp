import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import settings
from core.database import init_db
from routers import auth, rooms, messages, files, signaling, users

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


# ── Lifespan ──────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up — initialising database…")
    await init_db()
    logger.info("Database ready ✓")
    yield
    logger.info("Shutting down…")


# ── App ───────────────────────────────────────────────────────────────────────
# Allow up to 100 MB request bodies for file uploads
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

MAX_UPLOAD_SIZE = 100 * 1024 * 1024  # 100 MB

app = FastAPI(
    title="Nexus WebRTC Chat API",
    version="1.0.0",
    description=(
        "Full-suite WebRTC chat: rooms, messaging, video/audio calls, "
        "screen sharing, and file transfer."
    ),
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(rooms.router)
app.include_router(messages.router)
app.include_router(files.router)
app.include_router(signaling.router)   # WebSocket — no prefix, full path in router
app.include_router(users.router)

# ── Static file serving (uploaded files) ──────────────────────────────────────
if os.path.isdir(settings.UPLOAD_DIR):
    app.mount(
        "/uploads",
        StaticFiles(directory=settings.UPLOAD_DIR),
        name="uploads",
    )

# ── Health check ──────────────────────────────────────────────────────────────
@app.get("/health", tags=["meta"])
async def health():
    return {"status": "ok", "version": "1.0.0"}


# ── Dev entry point ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        ws="websockets",   # use the 'websockets' library for WS transport
    )
