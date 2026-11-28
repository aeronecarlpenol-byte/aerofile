"""
AEROFILE Backend — Upload Router
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional

from app.models.file_models import UploadResponse
from app.services.file_service import create_session, get_session, save_upload
from app.utils.exceptions import (
    FileTooLargeError,
    UnsupportedFormatError,
    SessionNotFoundError,
    SessionLimitError,
)

router = APIRouter(prefix="/api", tags=["upload"])


@router.post("/upload", response_model=UploadResponse)
async def upload_files(
    files: list[UploadFile] = File(...),
    session_id: Optional[str] = Form(None),
):
    """
    Upload one or more files. If session_id is not provided, creates a new session.
    Returns session info and uploaded file metadata.
    """
    # Resolve or create session
    if session_id:
        try:
            session = get_session(session_id)
        except SessionNotFoundError:
            session = await create_session()
    else:
        session = await create_session()

    uploaded = []
    errors = []

    for upload in files:
        try:
            file_meta = await save_upload(session.session_id, upload)
            uploaded.append(file_meta)
        except (FileTooLargeError, UnsupportedFormatError, SessionLimitError) as e:
            errors.append({"file": upload.filename, "error": e.message})
        except Exception as e:
            errors.append({"file": upload.filename, "error": str(e)})

    if not uploaded and errors:
        raise HTTPException(status_code=422, detail={"errors": errors})

    return UploadResponse(
        session_id=session.session_id,
        files=uploaded,
        message=f"{len(uploaded)} file(s) uploaded successfully."
        + (f" {len(errors)} file(s) failed." if errors else ""),
    )


@router.get("/session/{session_id}")
async def get_session_info(session_id: str):
    """Get files in a session."""
    try:
        session = get_session(session_id)
        return session
    except SessionNotFoundError as e:
        raise HTTPException(status_code=404, detail=e.message)


@router.delete("/session/{session_id}")
async def delete_session_endpoint(session_id: str):
    """Delete a session and all its files."""
    from app.services.file_service import delete_session
    delete_session(session_id)
    return {"message": "Session deleted."}
