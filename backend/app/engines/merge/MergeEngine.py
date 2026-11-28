"""
AEROFILE — Universal Merge Engine
Orchestrates validation, queue grouping, handler resolution, execution,
and post-merge output verification.
"""
import uuid
import shutil
from pathlib import Path
from typing import Optional

from app.config import settings
from app.engines.merge.base import (
    MergeFileItem,
    MergeOptions,
    MergeResult,
    ValidationReport,
)
from app.engines.merge.MergeQueue import MergeQueue
from app.engines.merge.MergeRegistry import MergeRegistry
from app.engines.merge.MergeValidator import MergeValidator
from app.utils.exceptions import ConversionError, EmptyMergeError


class MergeEngine:
    """Core orchestrator for the AEROFILE Universal Merge Engine."""

    def __init__(self, registry: Optional[MergeRegistry] = None) -> None:
        self.registry = registry or MergeRegistry()
        self.validator = MergeValidator()

    def _job_dir(self, job_id: str) -> Path:
        jdir = settings.TEMP_DIR / "jobs" / job_id
        jdir.mkdir(parents=True, exist_ok=True)
        return jdir

    def get_capabilities(self) -> dict:
        return self.registry.get_capabilities()

    def validate_files(
        self,
        files: list[MergeFileItem],
        options: Optional[MergeOptions] = None,
    ) -> tuple[ValidationReport, list[dict]]:
        """
        Validate a batch of files and group compatible formats.
        Returns (ValidationReport, compatible_groups_dicts).
        """
        options = options or MergeOptions()
        common = self.validator.validate_common(files)

        queue = MergeQueue(files)
        groups, unsupported = queue.group_compatible(self.registry)
        group_dicts = [
            {
                "group_id": g.group_id,
                "category": g.category,
                "handler_name": g.handler_name,
                "recommended_output_format": g.recommended_output_format,
                "supported_output_formats": g.supported_output_formats,
                "file_ids": [f.file_id for f in g.files],
                "filenames": [f.original_name for f in g.files],
            }
            for g in groups
        ]

        if not common.valid:
            return common, group_dicts

        if unsupported:
            names = ", ".join(u.original_name for u in unsupported)
            common.errors.append(
                f"No functional merge handler is available for: {names}."
            )
            common.valid = False
            return common, group_dicts

        handler = self.registry.find_handler(files, options.output_format)
        if handler is None:
            # Check if files are compatible without the requested output_format
            fallback_handler = self.registry.find_handler(files, None)
            if fallback_handler is not None:
                common.errors.append(
                    f"Output format '{options.output_format}' is not supported for "
                    f"{fallback_handler.name} files. Supported: {fallback_handler.supported_output_formats}."
                )
            else:
                types = sorted({f.detected_type for f in files})
                common.errors.append(
                    f"Selected files ({', '.join(types)}) cannot be merged together directly. "
                    f"Group compatible files into separate merge sessions."
                )
            common.valid = False
            return common, group_dicts

        handler_report = handler.validate(files, options)
        combined_warnings = common.warnings + handler_report.warnings
        combined_errors = common.errors + handler_report.errors

        return (
            ValidationReport(
                valid=len(combined_errors) == 0,
                errors=combined_errors,
                warnings=combined_warnings,
                duplicates=common.duplicates,
                handler_name=handler.name,
                recommended_output_format=handler_report.recommended_output_format,
                supported_output_formats=handler_report.supported_output_formats,
            ),
            group_dicts,
        )

    def merge(
        self,
        files: list[MergeFileItem],
        options: Optional[MergeOptions] = None,
    ) -> MergeResult:
        """
        Validate, execute, and verify a merge operation.
        Cleans up partial job directory on failure.
        """
        if not files:
            raise EmptyMergeError()

        options = options or MergeOptions()
        report, _ = self.validate_files(files, options)
        if not report.valid:
            raise ConversionError(" | ".join(report.errors))

        handler = self.registry.find_handler(files, options.output_format)
        if handler is None:
            raise ConversionError("No compatible merge handler found for the provided files.")

        job_id = str(uuid.uuid4())
        job_dir = self._job_dir(job_id)

        try:
            result = handler.merge(files, options, job_dir, job_id)
            ok, err = self.validator.verify_output(result.output_path)
            if not ok:
                raise ConversionError(err)
            result.warnings = list(report.warnings) + list(result.warnings)
            result.metadata = handler.get_output_metadata(result)
            return result
        except Exception:
            shutil.rmtree(job_dir, ignore_errors=True)
            raise


_engine_singleton: Optional[MergeEngine] = None


def get_merge_engine() -> MergeEngine:
    global _engine_singleton
    if _engine_singleton is None:
        _engine_singleton = MergeEngine()
    return _engine_singleton
