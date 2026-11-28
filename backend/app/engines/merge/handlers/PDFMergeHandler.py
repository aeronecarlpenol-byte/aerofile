"""
AEROFILE — PDF Merge Handler
Merges PDF files in exact user order using pypdf, preserving page dimensions,
orientation, bookmarks (outlines), and document metadata.
Also supports mixed PDF + Image -> PDF merging when requested.
"""
import io
import importlib.util
from pathlib import Path
from typing import Optional

from pypdf import PdfReader, PdfWriter
from PIL import Image, ImageOps

from app.engines.merge.base import (
    BaseMergeHandler,
    MergeFileItem,
    MergeOptions,
    MergeResult,
    ValidationReport,
)
from app.utils.exceptions import ConversionError

IMAGE_COMPAT_TYPES = {"png", "jpg", "jpeg", "webp", "bmp", "gif", "tiff"}


class PDFMergeHandler(BaseMergeHandler):
    name = "pdf"
    category = "documents"
    supported_input_types = {"pdf"}
    supported_output_formats = ["pdf"]

    @classmethod
    def is_available(cls) -> bool:
        return importlib.util.find_spec("pypdf") is not None

    def can_handle(self, files: list[MergeFileItem], output_format: Optional[str] = None) -> bool:
        if not files:
            return False
        if output_format and output_format.lower() != "pdf":
            return False
        types = {f.detected_type.lower() for f in files}
        # Handle pure PDFs, or mixed PDF + Image when outputting PDF
        if types <= {"pdf"}:
            return True
        if "pdf" in types and types <= ({"pdf"} | IMAGE_COMPAT_TYPES):
            return True
        return False

    def validate(self, files: list[MergeFileItem], options: MergeOptions) -> ValidationReport:
        errors: list[str] = []
        warnings: list[str] = []

        if options.output_format.lower() != "pdf":
            errors.append(f"PDFMergeHandler only outputs 'pdf', got '{options.output_format}'.")

        for item in files:
            ftype = item.detected_type.lower()
            if ftype == "pdf":
                try:
                    reader = PdfReader(str(item.path))
                    if reader.is_encrypted:
                        errors.append(
                            f"PDF '{item.original_name}' is password-protected/encrypted and cannot be merged without decryption."
                        )
                    elif len(reader.pages) == 0:
                        errors.append(f"PDF '{item.original_name}' contains 0 pages.")
                except Exception as e:
                    errors.append(f"PDF '{item.original_name}' is corrupted or unreadable: {e}")
            elif ftype in IMAGE_COMPAT_TYPES:
                try:
                    with Image.open(item.path) as img:
                        img.verify()
                except Exception as e:
                    errors.append(f"Image '{item.original_name}' is corrupted or unreadable: {e}")
            else:
                errors.append(f"Unsupported file type '{ftype}' for PDF merge: '{item.original_name}'.")

        return ValidationReport(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            handler_name=self.name,
            recommended_output_format="pdf",
            supported_output_formats=list(self.supported_output_formats),
        )

    def _image_to_pdf_reader(self, img_path: Path, quality: int) -> PdfReader:
        with Image.open(img_path) as raw:
            img = ImageOps.exif_transpose(raw)
            if img.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", img.size, (255, 255, 255))
                if img.mode == "P":
                    img = img.convert("RGBA")
                bg.paste(img, mask=img.split()[-1] if img.mode in ("RGBA", "LA") else None)
                img = bg
            elif img.mode != "RGB":
                img = img.convert("RGB")
            buf = io.BytesIO()
            img.save(buf, format="PDF", resolution=150.0, quality=quality)
            buf.seek(0)
            return PdfReader(buf)

    def merge(
        self,
        files: list[MergeFileItem],
        options: MergeOptions,
        output_dir: Path,
        job_id: str,
    ) -> MergeResult:
        options = self.configure(options)
        out_path = output_dir / "merged.pdf"
        warnings: list[str] = []

        rotation_map: dict[tuple[str, int], int] = {
            (op.file_id, op.page_index): op.rotation
            for op in options.page_operations
        }
        deleted_set: set[tuple[str, int]] = {
            (op.file_id, op.page_index)
            for op in options.deleted_pages
        }

        writer = PdfWriter()
        first_metadata: dict[str, str] = {}
        has_page_edits = bool(rotation_map or deleted_set)

        for item in files:
            ftype = item.detected_type.lower()
            try:
                if ftype == "pdf":
                    reader = PdfReader(str(item.path))
                    if reader.is_encrypted:
                        raise ConversionError(f"PDF '{item.original_name}' is encrypted.")
                else:
                    reader = self._image_to_pdf_reader(item.path, options.image_quality)
            except ConversionError:
                raise
            except Exception as e:
                raise ConversionError(f"Failed to read '{item.original_name}': {e}")

            if options.preserve_metadata and not first_metadata and ftype == "pdf" and reader.metadata:
                for k, v in reader.metadata.items():
                    if isinstance(k, str) and isinstance(v, str):
                        first_metadata[k] = v

            # Fast path when no per-page deletes/rotations for this file: preserve bookmarks via append
            file_has_edits = any(fid == item.file_id for fid, _ in rotation_map) or any(
                fid == item.file_id for fid, _ in deleted_set
            )

            if not file_has_edits and ftype == "pdf" and options.preserve_bookmarks:
                try:
                    writer.append(
                        reader,
                        outline_item=Path(item.original_name).stem,
                        import_outline=True,
                    )
                    continue
                except Exception:
                    # Fallback to page-by-page copy if outline import has malformed refs
                    warnings.append(
                        f"Bookmarks in '{item.original_name}' could not be imported cleanly; pages preserved."
                    )

            start_idx = len(writer.pages)
            for local_idx, page in enumerate(reader.pages):
                if (item.file_id, local_idx) in deleted_set:
                    continue
                writer.add_page(page)
                added_page = writer.pages[-1]
                angle = rotation_map.get((item.file_id, local_idx), 0)
                if angle:
                    added_page.rotate(angle)

            if options.preserve_bookmarks and len(writer.pages) > start_idx:
                try:
                    writer.add_outline_item(Path(item.original_name).stem, start_idx)
                except Exception:
                    pass

        if len(writer.pages) == 0:
            raise ConversionError(
                "Merge resulted in an empty PDF — all pages were deleted or files had no pages."
            )

        if options.preserve_metadata and first_metadata:
            try:
                writer.add_metadata(first_metadata)
            except Exception:
                pass

        with open(out_path, "wb") as f:
            writer.write(f)

        # Verify output is reopenable by PdfReader
        try:
            verify_reader = PdfReader(str(out_path))
            page_count = len(verify_reader.pages)
        except Exception as e:
            raise ConversionError(f"Merged PDF verification failed: {e}")

        return MergeResult(
            job_id=job_id,
            output_path=out_path,
            output_filename="merged.pdf",
            output_format="pdf",
            size_bytes=out_path.stat().st_size,
            page_count=page_count,
            warnings=warnings,
            metadata={
                "bookmarks_preserved": options.preserve_bookmarks and not has_page_edits,
                "source_count": len(files),
            },
        )
