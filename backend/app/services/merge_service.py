"""
AEROFILE Backend — Merge Service
Delegates merge execution and validation to the Universal Merge Engine.
"""
from pathlib import Path

from app.engines.merge import MergeFileItem, MergeOptions, MergeResult, get_merge_engine
from app.models.file_models import MergeRequest, MergeValidationRequest
from app.services.file_service import get_file_path, get_session
from app.utils.exceptions import ConversionError, EmptyMergeError


def _resolve_items(session_id: str, file_order: list[str]) -> tuple[list[MergeFileItem], list[str]]:
    session = get_session(session_id)
    file_map = {f.file_id: f for f in session.files}
    items: list[MergeFileItem] = []
    missing_warnings: list[str] = []

    for fid in file_order:
        meta = file_map.get(fid)
        if meta is None:
            missing_warnings.append(f"File ID {fid} not found in session — skipped.")
            continue
        try:
            path = get_file_path(session_id, fid)
        except FileNotFoundError:
            missing_warnings.append(f"File {meta.original_name} missing on disk — skipped.")
            continue
        items.append(
            MergeFileItem(
                file_id=meta.file_id,
                path=path,
                original_name=meta.original_name,
                detected_type=meta.detected_type,
                size_bytes=meta.size_bytes,
                page_count=meta.page_count,
            )
        )
    return items, missing_warnings


def _to_engine_options(req_opts, output_format: str, page_ops=None, deleted_pages=None) -> MergeOptions:
    return MergeOptions(
        output_format=output_format,
        page_operations=page_ops or [],
        deleted_pages=deleted_pages or [],
        preserve_bookmarks=req_opts.preserve_bookmarks,
        preserve_metadata=req_opts.preserve_metadata,
        image_quality=req_opts.image_quality,
        image_orientation=req_opts.image_orientation,
        image_sizing=req_opts.image_sizing,
        add_section_breaks=req_opts.add_section_breaks,
        preserve_styles=req_opts.preserve_styles,
        csv_delimiter=req_opts.csv_delimiter,
        worksheet_mode=req_opts.worksheet_mode,
        preserve_layouts=req_opts.preserve_layouts,
        audio_bitrate=req_opts.audio_bitrate,
        audio_sample_rate=req_opts.audio_sample_rate,
        audio_channels=req_opts.audio_channels,
        video_resolution=req_opts.video_resolution,
        video_codec=req_opts.video_codec,
        video_quality=req_opts.video_quality,
    )


def validate_merge(request: MergeValidationRequest) -> dict:
    engine = get_merge_engine()
    items, missing_warnings = _resolve_items(request.session_id, request.file_order)
    out_fmt = request.output_format.value if request.output_format else ""
    opts = _to_engine_options(request.options, out_fmt)
    report, groups = engine.validate_files(items, opts)
    return {
        "valid": report.valid,
        "errors": report.errors,
        "warnings": missing_warnings + report.warnings,
        "duplicates": report.duplicates,
        "handler_name": report.handler_name,
        "recommended_output_format": report.recommended_output_format,
        "supported_output_formats": report.supported_output_formats,
        "groups": groups,
    }


def execute_merge_universal(request: MergeRequest) -> MergeResult:
    if not request.file_order:
        raise EmptyMergeError()

    items, missing_warnings = _resolve_items(request.session_id, request.file_order)
    if not items:
        raise ConversionError("None of the requested files exist in the session.")

    opts = _to_engine_options(
        request.options,
        request.output_format.value,
        page_ops=request.page_operations,
        deleted_pages=request.deleted_pages,
    )
    engine = get_merge_engine()
    result = engine.merge(items, opts)
    result.warnings = missing_warnings + result.warnings
    return result


def execute_merge(request: MergeRequest) -> tuple[str, Path, list[str]]:
    """Backward-compatible wrapper returning (job_id, output_path, warnings)."""
    res = execute_merge_universal(request)
    return res.job_id, res.output_path, res.warnings
