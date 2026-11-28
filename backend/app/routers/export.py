"""
AEROFILE Backend — Export/Download Router
"""
from fastapi import APIRouter, HTTPException, Path as FPath
from fastapi.responses import FileResponse
from pathlib import Path

from app.config import settings

router = APIRouter(prefix="/api", tags=["export"])


def _get_job_file(job_id: str, filename: str = None) -> Path:
    jdir = settings.TEMP_DIR / "jobs" / job_id
    if not jdir.exists():
        raise HTTPException(404, f"Job {job_id} not found or expired.")
    if filename:
        p = jdir / filename
        if not p.exists():
            raise HTTPException(404, f"File {filename} not found in job {job_id}.")
        return p
    # Return first file if no specific filename requested
    files = list(jdir.iterdir())
    if not files:
        raise HTTPException(404, f"Job {job_id} has no output files.")
    return files[0]


@router.get("/download/{job_id}")
async def download_job_result(job_id: str):
    """Download the primary output file from a processing job."""
    out_path = _get_job_file(job_id)
    return FileResponse(
        path=str(out_path),
        filename=out_path.name,
        media_type="application/octet-stream",
    )


@router.get("/download/{job_id}/{filename}")
async def download_job_file(job_id: str, filename: str):
    """Download a specific file from a split/multi-output job."""
    out_path = _get_job_file(job_id, filename)
    return FileResponse(
        path=str(out_path),
        filename=filename,
        media_type="application/octet-stream",
    )
