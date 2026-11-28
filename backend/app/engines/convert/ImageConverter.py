"""
AEROFILE — Image Converter
Real image-to-image and image-to-PDF conversions using Pillow.
"""
from pathlib import Path
from PIL import Image, ImageOps
from pypdf import PdfReader

from app.utils.exceptions import ConversionError

IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "bmp", "tiff", "gif"}

PILLOW_FORMAT_MAP = {
    "png":  "PNG",
    "jpg":  "JPEG",
    "jpeg": "JPEG",
    "webp": "WEBP",
    "bmp":  "BMP",
    "tiff": "TIFF",
    "gif":  "GIF",
    "pdf":  "PDF",
}


def convert_image(src_path: Path, src_type: str, target_fmt: str, out_path: Path, quality: int = 85) -> Path:
    fmt = target_fmt.lower()
    pil_fmt = PILLOW_FORMAT_MAP.get(fmt)
    if not pil_fmt:
        raise ConversionError(f"Unsupported image target format: {target_fmt}")

    try:
        with Image.open(src_path) as raw:
            img = ImageOps.exif_transpose(raw)
            if fmt in ("jpg", "jpeg", "bmp", "pdf"):
                if img.mode in ("RGBA", "LA", "P"):
                    bg = Image.new("RGB", img.size, (255, 255, 255))
                    if img.mode == "P":
                        img = img.convert("RGBA")
                    bg.paste(img, mask=img.split()[-1] if img.mode in ("RGBA", "LA") else None)
                    img = bg
                elif img.mode != "RGB":
                    img = img.convert("RGB")
            elif fmt == "png" and img.mode == "CMYK":
                img = img.convert("RGB")

            save_kwargs: dict = {}
            if fmt in ("jpg", "jpeg", "webp"):
                save_kwargs["quality"] = quality
            if fmt == "pdf":
                save_kwargs["resolution"] = 150.0
                save_kwargs["quality"] = quality
            if fmt == "tiff":
                save_kwargs["compression"] = "tiff_deflate"

            img.save(str(out_path), format=pil_fmt, **save_kwargs)

        # Verify output is valid and reopenable
        if fmt == "pdf":
            reader = PdfReader(str(out_path))
            if len(reader.pages) < 1:
                raise ConversionError("Converted PDF has 0 pages.")
        else:
            with Image.open(out_path) as check:
                check.verify()
        return out_path
    except ConversionError:
        raise
    except Exception as e:
        raise ConversionError(f"Image conversion ({src_type} -> {fmt}) failed: {e}")
