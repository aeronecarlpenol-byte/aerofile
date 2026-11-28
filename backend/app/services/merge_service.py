"""
AEROFILE Backend — Merge Service
Universal Merge: combine ANY mix of supported files into one PDF.
Supports ordering, per-page rotation, and page deletion.
"""
import uuid
import shutil
from pathlib import Path

import fitz  # PyMuPDF

from app.config import settings
from app.models.file_models import MergeRequest, PageOperation
from app.services.convert_service import to_pdf
from app.services.file_service import get_file_path, get_session
from app.utils.exceptions import ConversionError, EmptyMergeError


def _job_path(job_id: str, filename: str) -> Path:
    jdir = settings.TEMP_DIR / "jobs" / job_id
    jdir.mkdir(parents=True, exist_ok=True)
    return jdir / filename


def execute_merge(request: MergeRequest) -> tuple[str, Path, list[str]]:
    """
    Merge files in order into a single PDF.

    Steps:
      1. Resolve each file_id → actual file path + detected type
      2. Convert each to PDF if necessary
      3. Append all pages into a master PyMuPDF document
      4. Apply per-page rotations
      5. Apply page deletions
      6. Save final PDF

    Returns (job_id, output_path, warnings).
    """
    if not request.file_order:
        raise EmptyMergeError()

    session = get_session(request.session_id)
    file_map = {f.file_id: f for f in session.files}

    job_id = str(uuid.uuid4())
    out_path = _job_path(job_id, "merged.pdf")
    warnings: list[str] = []

    # Build rotation lookup: (file_id, 0-based-page-within-file) → angle
    rotation_map: dict[tuple[str, int], int] = {}
    for op in request.page_operations:
        rotation_map[(op.file_id, op.page_index)] = op.rotation

    # Build deletion set: (file_id, 0-based-page-within-file)
    deleted_set: set[tuple[str, int]] = {
        (op.file_id, op.page_index) for op in request.deleted_pages
    }

    master = fitz.open()

    for file_id in request.file_order:
        meta = file_map.get(file_id)
        if meta is None:
            warnings.append(f"File ID {file_id} not found in session — skipped.")
            continue

        try:
            src_path = get_file_path(request.session_id, file_id)
        except FileNotFoundError:
            warnings.append(f"File {meta.original_name} missing on disk — skipped.")
            continue

        # Convert to PDF if needed
        if meta.detected_type != "pdf":
            try:
                _, pdf_path = to_pdf(src_path, meta.detected_type)
            except ConversionError as e:
                warnings.append(f"Could not convert {meta.original_name}: {e.message}")
                continue
        else:
            pdf_path = src_path

        # Open the per-file PDF
        try:
            src_doc = fitz.open(str(pdf_path))
        except Exception as e:
            warnings.append(f"Cannot open {meta.original_name} as PDF: {e}")
            continue

        # Insert pages, applying per-page operations
        for local_pg_idx in range(src_doc.page_count):
            # Check deletion
            if (file_id, local_pg_idx) in deleted_set:
                continue

            # Insert this page into master
            master.insert_pdf(src_doc, from_page=local_pg_idx, to_page=local_pg_idx)
            master_pg_idx = master.page_count - 1
            master_page = master[master_pg_idx]

            # Apply rotation if specified
            angle = rotation_map.get((file_id, local_pg_idx), 0)
            if angle:
                master_page.set_rotation((master_page.rotation + angle) % 360)

        src_doc.close()

    if master.page_count == 0:
        master.close()
        raise ConversionError(
            "Merge resulted in an empty PDF — all files failed or all pages were deleted."
        )

    master.save(str(out_path), garbage=4, deflate=True)
    master.close()
    return job_id, out_path, warnings
