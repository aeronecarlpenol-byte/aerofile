"""
AEROFILE — Merge Validator
Performs pre-merge integrity, duplicate, size, and compatibility checks.
"""
import hashlib
from pathlib import Path
from app.config import settings
from app.engines.merge.base import MergeFileItem, MergeOptions, ValidationReport


def _sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 in streaming chunks so large files stay memory-safe."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


class MergeValidator:
    """Validates a batch of queued files before delegating to a handler."""

    @staticmethod
    def validate_common(files: list[MergeFileItem]) -> ValidationReport:
        errors: list[str] = []
        warnings: list[str] = []
        duplicates: list[str] = []

        if not files:
            errors.append("No files provided for merging.")
            return ValidationReport(valid=False, errors=errors)

        seen_hashes: dict[str, str] = {}
        seen_ids: set[str] = set()

        for item in files:
            if item.file_id in seen_ids:
                warnings.append(f"Duplicate queue entry for '{item.original_name}' removed/flagged.")
            seen_ids.add(item.file_id)

            if not item.path.exists() or not item.path.is_file():
                errors.append(f"File '{item.original_name}' is missing from session storage.")
                continue

            actual_size = item.path.stat().st_size
            if actual_size == 0:
                errors.append(f"File '{item.original_name}' is empty (0 bytes) and cannot be merged.")
                continue

            if actual_size > settings.MAX_FILE_SIZE:
                errors.append(
                    f"File '{item.original_name}' exceeds the maximum allowed size of "
                    f"{settings.MAX_FILE_SIZE // (1024 * 1024)} MB."
                )
                continue

            digest = _sha256_file(item.path)
            if digest in seen_hashes:
                duplicates.append(item.original_name)
                warnings.append(
                    f"'{item.original_name}' has identical content to '{seen_hashes[digest]}'."
                )
            else:
                seen_hashes[digest] = item.original_name

        return ValidationReport(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            duplicates=duplicates,
        )

    @staticmethod
    def verify_output(output_path: Path) -> tuple[bool, str]:
        """Verify that the merged output exists, is non-empty, and is readable."""
        if not output_path.exists() or not output_path.is_file():
            return False, "Merged output file was not created."
        size = output_path.stat().st_size
        if size == 0:
            return False, "Merged output file is empty (0 bytes)."
        try:
            with open(output_path, "rb") as f:
                f.read(16)
        except OSError as e:
            return False, f"Merged output file is not readable: {e}"
        return True, ""
