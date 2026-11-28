"""
AEROFILE Backend — Merge Router
Exposes Universal Merge Engine capabilities, pre-merge validation, and merge execution.
"""
from fastapi import APIRouter, HTTPException

from app.engines.merge import get_merge_engine
from app.models.file_models import MergeRequest, MergeValidationRequest, JobResult
from app.services.merge_service import execute_merge_universal, validate_merge
from app.utils.exceptions import (
    EmptyMergeError,
    ConversionError,
    SessionNotFoundError,
)

router = APIRouter(prefix="/api", tags=["merge"])


@router.get("/merge/capabilities")
async def get_merge_capabilities():
    """Return currently enabled merge formats and handlers based on runtime dependencies."""
    return get_merge_engine().get_capabilities()


@router.post("/merge/validate")
async def validate_merge_endpoint(request: MergeValidationRequest):
    """Validate queued files, detect duplicates/errors, and group compatible formats."""
    try:
        return validate_merge(request)
    except SessionNotFoundError as e:
        raise HTTPException(status_code=404, detail=e.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Validation failed: {str(e)}")


@router.post("/merge", response_model=JobResult)
async def merge_files(request: MergeRequest):
    """
    Merge multiple compatible files using the Universal Merge Engine.
    Supports custom ordering, format-specific configuration, and output verification.
    """
    try:
        res = execute_merge_universal(request)
        return JobResult(
            job_id=res.job_id,
            output_filename=res.output_filename,
            output_format=res.output_format,
            size_bytes=res.size_bytes,
            page_count=res.page_count,
            download_url=f"/api/download/{res.job_id}",
            warnings=res.warnings,
        )
    except EmptyMergeError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except ConversionError as e:
        raise HTTPException(status_code=422, detail=e.message)
    except SessionNotFoundError as e:
        raise HTTPException(status_code=404, detail=e.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Merge failed: {str(e)}")
