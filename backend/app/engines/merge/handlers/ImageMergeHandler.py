"""
AEROFILE — Image Merge Handler
Combines PNG, JPG/JPEG, WEBP, BMP, TIFF images into a multipage PDF or multipage TIFF,
preserving aspect ratios and avoiding unnecessary recompression.
"""
import importlib.util
from pathlib import Path
from typing import Optional

from PIL import Image, ImageOps
from pypdf import PdfReader

from app.engines.merge.base import (
    BaseMergeHandler,
    MergeFileItem,
    MergeOptions,
    MergeResult,
    ValidationReport,
)
from app.utils.exceptions import ConversionError


class ImageMergeHandler(BaseMergeHandler):
    name = "image"
    category = "images"
    supported_input_types = {"png", "jpg", "jpeg", "webp", "bmp", "tiff"}
    supported_output_formats = ["pdf", "tiff"]

    @classmethod
    def is_available(cls) -> bool:
        return importlib.util.find_spec("PIL") is not None

    def can_handle(self, files: list[MergeFileItem], output_format: Optional[str] = None) -> bool:
        if not files:
            return False
        if output_format and output_format.lower() not in self.supported_output_formats:
            return False
        return all(f.detected_type.lower() in self.supported_input_types for f in files)

    def validate(self, files: list[MergeFileItem], options: MergeOptions) -> ValidationReport:
        errors: list[str] = []
        warnings: list[str] = []

        fmt = (options.output_format or "pdf").lower()
        if fmt not in self.supported_output_formats:
            errors.append(
                f"ImageMergeHandler supports {self.supported_output_formats}, got '{fmt}'."
            )

        for item in files:
            try:
                with Image.open(item.path) as img:
                    img.verify()
            except Exception as e:
                errors.append(f"Image '{item.original_name}' is corrupted or unreadable: {e}")

        return ValidationReport(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            handler_name=self.name,
            recommended_output_format="pdf",
            supported_output_formats=list(self.supported_output_formats),
        )

    def _prepare_image(
        self,
        path: Path,
        orientation: str,
        sizing: str,
        target_size: Optional[tuple[int, int]],
    ) -> Image.Image:
        img = Image.open(path)
        img = ImageOps.exif_transpose(img)

        # Normalize alpha onto white background for PDF compatibility
        if img.mode in ("RGBA", "LA", "P"):
            bg = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "P":
                img = img.convert("RGBA")
            bg.paste(img, mask=img.split()[-1] if img.mode in ("RGBA", "LA") else None)
            img = bg
        elif img.mode != "RGB":
            img = img.convert("RGB")

        w, h = img.size
        if orientation == "portrait" and w > h:
            img = img.rotate(90, expand=True)
        elif orientation == "landscape" and h > w:
            img = img.rotate(90, expand=True)

        if sizing == "fit_a4":
            # A4 at 150 DPI: 1240 x 1754 (portrait) or 1754 x 1240 (landscape)
            canvas_size = (1754, 1240) if img.width > img.height else (1240, 1754)
            img.thumbnail(canvas_size, Image.Resampling.LANCZOS)
            canvas = Image.new("RGB", canvas_size, (255, 255, 255))
            offset = ((canvas_size[0] - img.width) // 2, (canvas_size[1] - img.height) // 2)
            canvas.paste(img, offset)
            img = canvas
        elif sizing == "match_first" and target_size is not None:
            img.thumbnail(target_size, Image.Resampling.LANCZOS)
            canvas = Image.new("RGB", target_size, (255, 255, 255))
            offset = ((target_size[0] - img.width) // 2, (target_size[1] - img.height) // 2)
            canvas.paste(img, offset)
            img = canvas

        return img

    def merge(
        self,
        files: list[MergeFileItem],
        options: MergeOptions,
        output_dir: Path,
        job_id: str,
    ) -> MergeResult:
        options = self.configure(options)
        fmt = (options.output_format or "pdf").lower()
        out_filename = f"merged.{fmt}"
        out_path = output_dir / out_filename

        prepared: list[Image.Image] = []
        target_size: Optional[tuple[int, int]] = None

        try:
            for idx, item in enumerate(files):
                img = self._prepare_image(
                    item.path,
                    options.image_orientation,
                    options.image_sizing,
                    target_size,
                )
                if idx == 0:
                    target_size = img.size
                prepared.append(img)

            if not prepared:
                raise ConversionError("No valid images to merge.")

            if fmt == "pdf":
                prepared[0].save(
                    out_path,
                    format="PDF",
                    save_all=True,
                    append_images=prepared[1:],
                    resolution=150.0,
                    quality=options.image_quality,
                )
                verify_reader = PdfReader(str(out_path))
                page_count = len(verify_reader.pages)
            elif fmt == "tiff":
                prepared[0].save(
                    out_path,
                    format="TIFF",
                    save_all=True,
                    append_images=prepared[1:],
                    compression="tiff_deflate",
                )
                with Image.open(out_path) as verify_img:
                    page_count = getattr(verify_img, "n_frames", len(prepared))
            else:
                raise ConversionError(f"Unsupported image merge output format: {fmt}")
        finally:
            for im in prepared:
                try:
                    im.close()
                except Exception:
                    pass

        return MergeResult(
            job_id=job_id,
            output_path=out_path,
            output_filename=out_filename,
            output_format=fmt,
            size_bytes=out_path.stat().st_size,
            page_count=page_count,
            metadata={
                "image_count": len(files),
                "quality": options.image_quality,
                "orientation": options.image_orientation,
                "sizing": options.image_sizing,
            },
        )
