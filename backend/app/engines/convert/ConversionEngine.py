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
from app.engines.convert.ConversionRegistry import ConversionRegistry
from app.engines.convert.DataConverter import (
    csv_to_json,
    html_to_markdown,
    html_to_txt,
    json_to_csv,
    json_to_xml,
    markdown_to_html,
    pdf_to_txt,
    text_to_pdf,
    xml_to_json,
)
from app.engines.convert.ImageConverter import IMAGE_EXTENSIONS, convert_image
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
        out_name = f"{stem}.{tgt}"
        out_path = jdir / out_name

        # Prevent filename collision inside batch job dir
        counter = 1
        while out_path.exists():
            out_name = f"{stem}_{counter}.{tgt}"
            out_path = jdir / out_name
            counter += 1

        if src in IMAGE_EXTENSIONS:
            convert_image(src_path, src, tgt, out_path, quality=quality)
        elif src == "txt" and tgt == "pdf":
            text_to_pdf(src_path, out_path)
        elif src == "md" and tgt == "pdf":
            text_to_pdf(src_path, out_path)
        elif src == "md" and tgt == "html":
            markdown_to_html(src_path, out_path)
        elif src == "html" and tgt == "md":
            html_to_markdown(src_path, out_path)
        elif src == "html" and tgt == "txt":
            html_to_txt(src_path, out_path)
        elif src == "json" and tgt == "csv":
            json_to_csv(src_path, out_path)
        elif src == "csv" and tgt == "json":
            csv_to_json(src_path, out_path)
        elif src == "csv" and tgt == "xlsx":
            csv_to_xlsx(src_path, out_path)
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
        elif tgt in ("pdf", "docx"):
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
                )
                generated_paths.append(res["output_path"])
                results.append({
                    "file_id": item["file_id"],
                    "original_name": item["original_name"],
                    "status": "completed",
                    "output_filename": res["output_filename"],
                    "output_format": res["output_format"],
                    "size_bytes": res["size_bytes"],
                    "duration_ms": res["duration_ms"],
                    "download_url": f"/api/download/{batch_job_id}/{res['output_filename']}",
                })
            except Exception as e:
                results.append({
                    "file_id": item["file_id"],
                    "original_name": item["original_name"],
                    "status": "failed",
                    "error": str(e),
                })

        if generated_paths:
            with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for p in generated_paths:
                    zf.write(p, arcname=p.name)

        return {
            "job_id": batch_job_id,
            "zip_download_url": f"/api/download/{batch_job_id}/aerofile_converted_batch.zip" if generated_paths else None,
            "results": results,
            "completed_count": len(generated_paths),
            "failed_count": len(items) - len(generated_paths),
        }


_conv_singleton: Optional[ConversionEngine] = None


def get_conversion_engine() -> ConversionEngine:
    global _conv_singleton
    if _conv_singleton is None:
        _conv_singleton = ConversionEngine()
    return _conv_singleton
