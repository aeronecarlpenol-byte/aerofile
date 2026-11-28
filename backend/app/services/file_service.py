"""
AEROFILE Backend — File Service
Handles uploads, session management, temp storage, cleanup.
"""
import uuid
import shutil
import asyncio
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Optional

import aiofiles
from fastapi import UploadFile

from app.config import settings
from app.models.file_models import UploadedFile, SessionInfo
from app.utils.validators import detect_file_type, validate_filename
from app.utils.exceptions import (
    FileTooLargeError,
    UnsupportedFormatError,
    SessionNotFoundError,
    SessionLimitError,
)


# In-memory session registry (production: use Redis)
_sessions: dict[str, SessionInfo] = {}


def _session_dir(session_id: str) -> Path:
    return settings.TEMP_DIR / session_id


def _job_dir(job_id: str) -> Path:
    p = settings.TEMP_DIR / "jobs" / job_id
    p.mkdir(parents=True, exist_ok=True)
    return p


async def create_session() -> SessionInfo:
    session_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    session = SessionInfo(
        session_id=session_id,
        files=[],
        total_size_bytes=0,
        created_at=now,
        expires_at=now + timedelta(seconds=settings.SESSION_TTL),
    )
    _sessions[session_id] = session
    _session_dir(session_id).mkdir(parents=True, exist_ok=True)
    return session


def get_session(session_id: str) -> SessionInfo:
    session = _sessions.get(session_id)
    if session is None:
        raise SessionNotFoundError(session_id)
    if datetime.now(timezone.utc) > session.expires_at:
        delete_session(session_id)
        raise SessionNotFoundError(session_id)
    return session


def delete_session(session_id: str) -> None:
    _sessions.pop(session_id, None)
    sdir = _session_dir(session_id)
    if sdir.exists():
        shutil.rmtree(sdir, ignore_errors=True)


async def save_upload(
    session_id: str, upload: UploadFile
) -> UploadedFile:
    """Validate and persist an uploaded file into the session directory."""
    session = get_session(session_id)

    if len(session.files) >= settings.MAX_FILES_PER_SESSION:
        raise SessionLimitError(
            f"Session file limit reached (max {settings.MAX_FILES_PER_SESSION} files)."
        )

    # Read header for magic byte check
    header = await upload.read(512)
    await upload.seek(0)

    safe_name = validate_filename(upload.filename or "file")
    ext = Path(safe_name).suffix.lower()
    detected = detect_file_type(header, ext)
    if detected is None:
        raise UnsupportedFormatError(safe_name, ext or "unknown")

    file_id = str(uuid.uuid4())
    dest_path = _session_dir(session_id) / f"{file_id}{ext}"

    total = 0
    async with aiofiles.open(dest_path, "wb") as f:
        while True:
            chunk = await upload.read(1024 * 1024)  # 1 MB chunks
            if not chunk:
                break
            total += len(chunk)
            if total > settings.MAX_FILE_SIZE:
                dest_path.unlink(missing_ok=True)
                raise FileTooLargeError(safe_name, total, settings.MAX_FILE_SIZE)
            if session.total_size_bytes + total > settings.MAX_SESSION_SIZE:
                dest_path.unlink(missing_ok=True)
                raise SessionLimitError(
                    f"Session size limit ({settings.MAX_SESSION_SIZE / 1_048_576:.0f} MB) exceeded."
                )
            await f.write(chunk)

    # Count pages for PDFs (prefer PyMuPDF if available, fall back to pypdf)
    page_count = None
    if detected == "pdf":
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(str(dest_path))
            page_count = doc.page_count
            doc.close()
        except Exception:
            try:
                from pypdf import PdfReader
                reader = PdfReader(str(dest_path))
                if not reader.is_encrypted:
                    page_count = len(reader.pages)
            except Exception:
                page_count = None

    uploaded = UploadedFile(
        file_id=file_id,
        original_name=safe_name,
        detected_type=detected,
        size_bytes=total,
        page_count=page_count,
        uploaded_at=datetime.now(timezone.utc),
    )
    session.files.append(uploaded)
    session.total_size_bytes += total
    return uploaded


def get_file_path(session_id: str, file_id: str) -> Path:
    session = get_session(session_id)
    for f in session.files:
        if f.file_id == file_id:
            ext = Path(f.original_name).suffix.lower()
            p = _session_dir(session_id) / f"{file_id}{ext}"
            if p.exists():
                return p
            # Try without ext as fallback
            for candidate in _session_dir(session_id).glob(f"{file_id}*"):
                return candidate
    raise FileNotFoundError(f"File {file_id} not found in session {session_id}")


def get_job_output_path(job_id: str) -> Path:
    jdir = settings.TEMP_DIR / "jobs" / job_id
    if not jdir.exists():
        raise FileNotFoundError(f"Job {job_id} not found")
    for f in jdir.iterdir():
        return f
    raise FileNotFoundError(f"Job {job_id} has no output file")


async def cleanup_expired_sessions() -> int:
    """Remove expired sessions and stale job directories; called periodically."""
    now = datetime.now(timezone.utc)
    expired = [
        sid for sid, s in list(_sessions.items())
        if now > s.expires_at
    ]
    for sid in expired:
        delete_session(sid)

    # Also clean up expired job output directories older than SESSION_TTL
    jobs_root = settings.TEMP_DIR / "jobs"
    if jobs_root.exists():
        cutoff = now.timestamp() - settings.SESSION_TTL
        for jdir in jobs_root.iterdir():
            if jdir.is_dir():
                try:
                    if jdir.stat().st_mtime < cutoff:
                        shutil.rmtree(jdir, ignore_errors=True)
                except OSError:
                    pass

    return len(expired)
