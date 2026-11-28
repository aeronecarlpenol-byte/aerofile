"""
AEROFILE — Universal Conversion Engine
Executes single and batch conversions, validates outputs, and packages batch results as ZIP.
"""
import time
import uuid
import zipfile
from pathlib import Path
from typing import Optional

from app.config import settings
from app.engines.convert.ArchiveConverter import ARCHIVE_EXTENSIONS, convert_archive
from app.engines.convert.ConversionRegistry import ConversionRegistry
from app.engines.convert.DataConverter import (
    csv_to_json,
    csv_to_tsv,
    html_to_markdown,
    html_to_pdf,
    html_to_txt,
    json_to_csv,
    json_to_tsv,
    json_to_xml,
    markdown_to_html,
    markdown_to_txt,
    pdf_to_txt,
    rtf_to_txt,
    text_to_pdf,
    tsv_to_csv,
    tsv_to_json,
    txt_to_html,
    txt_to_markdown,
    xml_to_json,
)
from app.engines.convert.ImageConverter import IMAGE_EXTENSIONS, convert_image
from app.engines.convert.MediaConverter import AUDIO_EXTENSIONS, VIDEO_EXTENSIONS, convert_media
from app.engines.convert.OfficeConverter import (
    csv_to_xlsx,
    docx_to_txt,
    libreoffice_convert,
    pdf_to_image_fitz,
    xlsx_to_csv,
)
from app.utils.exceptions import ConversionError


class ConversionEngine:
    def __init__(self) -> None:
        self.registry = ConversionRegistry()

    def _job_dir(self, job_id: str) -> Path:
        jdir = settings.TEMP_DIR / "jobs" / job_id
        jdir.mkdir(parents=True, exist_ok=True)
        return jdir

    def get_capabilities(self) -> dict:
        return self.registry.get_capabilities()

    def convert_one(
        self,
        src_path: Path,
        src_type: str,
        original_name: str,
        target_fmt: str,
        quality: int = 85,
        job_id: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        preserve_aspect_ratio: bool = True,
        preserve_transparency: bool = True,
        preserve_metadata: bool = True,
    ) -> dict:
        src = src_type.lower()
        if src == "jpeg":
            src = "jpg"
        tgt = target_fmt.lower()
        if tgt == "jpeg":
            tgt = "jpg"

        if not src_path.exists() or src_path.stat().st_size == 0:
            raise ConversionError(f"Source file '{original_name}' is missing or empty.")

        if not self.registry.is_supported(src, tgt):
            raise ConversionError(
                f"Conversion '{src.upper()} → {tgt.upper()}' is not supported in the current runtime."
            )

        t0 = time.perf_counter()
        jid = job_id or str(uuid.uuid4())
        jdir = self._job_dir(jid)
        stem = Path(original_name).stem or "converted"
        out_ext = "tar.gz" if tgt == "gz" and src in ARCHIVE_EXTENSIONS else tgt
        out_name = f"{stem}.{out_ext}"
        out_path = jdir / out_name

        # Prevent filename collision inside batch job dir
        counter = 1
        while out_path.exists():
            out_name = f"{stem}_{counter}.{out_ext}"
            out_path = jdir / out_name
            counter += 1

        if src in IMAGE_EXTENSIONS:
            convert_image(
                src_path,
                src,
                tgt,
                out_path,
                quality=quality,
                width=width,
                height=height,
                preserve_aspect_ratio=preserve_aspect_ratio,
                preserve_transparency=preserve_transparency,
                preserve_metadata=preserve_metadata,
            )
        elif src in ARCHIVE_EXTENSIONS and tgt in ARCHIVE_EXTENSIONS:
            convert_archive(src_path, src, tgt, out_path)
        elif src in (AUDIO_EXTENSIONS | VIDEO_EXTENSIONS):
            convert_media(src_path, src, tgt, out_path)
        elif src == "txt" and tgt == "pdf":
            text_to_pdf(src_path, out_path)
        elif src == "txt" and tgt == "md":
            txt_to_markdown(src_path, out_path)
        elif src == "txt" and tgt == "html":
            txt_to_html(src_path, out_path)
        elif src == "md" and tgt == "pdf":
            text_to_pdf(src_path, out_path)
        elif src == "md" and tgt == "html":
            markdown_to_html(src_path, out_path)
        elif src == "md" and tgt == "txt":
            markdown_to_txt(src_path, out_path)
        elif src == "html" and tgt == "md":
            html_to_markdown(src_path, out_path)
        elif src == "html" and tgt == "txt":
            html_to_txt(src_path, out_path)
        elif src == "html" and tgt == "pdf":
            html_to_pdf(src_path, out_path)
        elif src == "rtf" and tgt == "txt":
            rtf_to_txt(src_path, out_path)
        elif src == "json" and tgt == "csv":
            json_to_csv(src_path, out_path)
        elif src == "json" and tgt == "tsv":
            json_to_tsv(src_path, out_path)
        elif src == "csv" and tgt == "json":
            csv_to_json(src_path, out_path)
        elif src == "csv" and tgt == "tsv":
            csv_to_tsv(src_path, out_path)
        elif src == "csv" and tgt == "xlsx":
            csv_to_xlsx(src_path, out_path)
        elif src == "tsv" and tgt == "csv":
            tsv_to_csv(src_path, out_path)
        elif src == "tsv" and tgt == "json":
            tsv_to_json(src_path, out_path)
        elif src == "xml" and tgt == "json":
            xml_to_json(src_path, out_path)
        elif src == "json" and tgt == "xml":
            json_to_xml(src_path, out_path)
        elif src == "pdf" and tgt == "txt":
            pdf_to_txt(src_path, out_path)
        elif src == "pdf" and tgt in ("png", "jpg"):
            pdf_to_image_fitz(src_path, out_path, tgt, quality=quality)
        elif src == "docx" and tgt == "txt":
            docx_to_txt(src_path, out_path)
        elif src == "xlsx" and tgt == "csv":
            xlsx_to_csv(src_path, out_path)
        elif tgt in ("pdf", "docx", "html", "odt", "ods", "pptx", "txt"):
            libreoffice_convert(src_path, jdir, tgt, out_path)
        else:
            raise ConversionError(f"No converter registered for {src} -> {tgt}.")

        if not out_path.exists() or out_path.stat().st_size == 0:
            raise ConversionError("Conversion produced an empty output file.")

        page_count = None
        if tgt == "pdf":
            from pypdf import PdfReader
            page_count = len(PdfReader(str(out_path)).pages)

        duration_ms = round((time.perf_counter() - t0) * 1000)
        return {
            "job_id": jid,
            "output_filename": out_name,
            "output_path": out_path,
            "output_format": tgt,
            "size_bytes": out_path.stat().st_size,
            "original_size_bytes": src_path.stat().st_size,
            "page_count": page_count,
            "duration_ms": duration_ms,
            "is_lossy": self.registry.is_lossy(src, tgt),
        }

    def convert_batch(self, items: list[dict]) -> dict:
        """
        Convert multiple files and package all successful outputs into a ZIP archive.
        items: list of {file_id, src_path, src_type, original_name, output_format, quality}
        """
        batch_job_id = str(uuid.uuid4())
        batch_dir = self._job_dir(batch_job_id)
        zip_path = batch_dir / "aerofile_converted_batch.zip"

        results = []
        generated_paths: list[Path] = []

        for item in items:
            try:
                res = self.convert_one(
                    src_path=item["src_path"],
                    src_type=item["src_type"],
                    original_name=item["original_name"],
                    target_fmt=item["output_format"],
                    quality=item.get("quality", 85),
                    job_id=batch_job_id,
                    width=item.get("width"),
                    height=item.get("height"),
                    preserve_aspect_ratio=item.get("preserve_aspect_ratio", True),
                    preserve_transparency=item.get("preserve_transparency", True),
                    preserve_metadata=item.get("preserve_metadata", True),
                )
                generated_paths.append(res["output_path"])
                results.append({
                    "file_id": item["file_id"],
                    "status": "completed",
                    "output_filename": res["output_filename"],
                    "output_format": res["output_format"],
                    "size_bytes": res["size_bytes"],
                    "duration_ms": res["duration_ms"],
                    "is_lossy": res["is_lossy"],
                    "error": None,
                })
            except Exception as e:
                results.append({
                    "file_id": item["file_id"],
                    "status": "failed",
                    "output_filename": None,
                    "output_format": item["output_format"],
                    "size_bytes": None,
                    "duration_ms": None,
                    "is_lossy": False,
                    "error": str(e),
                })

        if generated_paths:
            with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for p in generated_paths:
                    zf.write(p, arcname=p.name)

        return {
            "batch_job_id": batch_job_id,
            "zip_download_url": f"/api/download/{batch_job_id}" if generated_paths else None,
            "completed_count": len(generated_paths),
            "failed_count": len(results) - len(generated_paths),
            "results": results,
        }


_engine_instance: ConversionEngine | None = None


def get_conversion_engine() -> ConversionEngine:
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = ConversionEngine()
    return _engine_instance
