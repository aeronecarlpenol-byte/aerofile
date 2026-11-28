"""
AEROFILE — Image Converter & Image Tools
Real image-to-image, image-to-PDF conversions, resize/crop/rotate/compress,
and metadata inspection using Pillow.
"""
from pathlib import Path
from typing import Optional
from PIL import ExifTags, Image, ImageOps
from pypdf import PdfReader

from app.utils.exceptions import ConversionError

IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "bmp", "tiff", "gif", "ico", "avif"}
LOSSY_IMAGE_FORMATS = {"jpg", "jpeg", "webp", "avif"}

PILLOW_FORMAT_MAP = {
    "png":  "PNG",
    "jpg":  "JPEG",
    "jpeg": "JPEG",
    "webp": "WEBP",
    "bmp":  "BMP",
    "tiff": "TIFF",
    "gif":  "GIF",
    "ico":  "ICO",
    "avif": "AVIF",
    "pdf":  "PDF",
}


def _apply_resize(
    img: Image.Image,
    width: Optional[int],
    height: Optional[int],
    preserve_aspect_ratio: bool = True,
) -> Image.Image:
    if not width and not height:
        return img
    orig_w, orig_h = img.size
    if preserve_aspect_ratio:
        if width and height:
            ratio = min(width / orig_w, height / orig_h)
            target_w = max(1, round(orig_w * ratio))
            target_h = max(1, round(orig_h * ratio))
        elif width:
            target_w = max(1, width)
            target_h = max(1, round(orig_h * (target_w / orig_w)))
        else:
            target_h = max(1, height or orig_h)
            target_w = max(1, round(orig_w * (target_h / orig_h)))
    else:
        target_w = max(1, width or orig_w)
        target_h = max(1, height or orig_h)
    return img.resize((target_w, target_h), Image.Resampling.LANCZOS)


def _prepare_mode(img: Image.Image, fmt: str, preserve_transparency: bool = True) -> Image.Image:
    opaque_only = fmt in ("jpg", "jpeg", "bmp", "pdf") or not preserve_transparency
    if opaque_only:
        if img.mode in ("RGBA", "LA", "P"):
            bg = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "P":
                img = img.convert("RGBA")
            bg.paste(img, mask=img.split()[-1] if img.mode in ("RGBA", "LA") else None)
            return bg
        if img.mode != "RGB":
            return img.convert("RGB")
    elif fmt == "png" and img.mode == "CMYK":
        return img.convert("RGB")
    elif fmt == "ico":
        if img.mode not in ("RGBA", "RGB"):
            return img.convert("RGBA")
    return img


def convert_image(
    src_path: Path,
    src_type: str,
    target_fmt: str,
    out_path: Path,
    quality: int = 85,
    width: Optional[int] = None,
    height: Optional[int] = None,
    preserve_aspect_ratio: bool = True,
    preserve_transparency: bool = True,
    preserve_metadata: bool = True,
) -> Path:
    fmt = target_fmt.lower()
    pil_fmt = PILLOW_FORMAT_MAP.get(fmt)
    if not pil_fmt:
        raise ConversionError(f"Unsupported image target format: {target_fmt}")

    try:
        with Image.open(src_path) as raw:
            exif_bytes = raw.info.get("exif") if preserve_metadata else None
            img = ImageOps.exif_transpose(raw)
            img = _apply_resize(img, width, height, preserve_aspect_ratio=preserve_aspect_ratio)
            if fmt == "ico" and (img.width > 256 or img.height > 256):
                img.thumbnail((256, 256), Image.Resampling.LANCZOS)
            img = _prepare_mode(img, fmt, preserve_transparency=preserve_transparency)

            save_kwargs: dict = {}
            if fmt in ("jpg", "jpeg", "webp", "avif"):
                save_kwargs["quality"] = quality
            if fmt == "png":
                save_kwargs["optimize"] = True
            if fmt == "pdf":
                save_kwargs["resolution"] = 150.0
                save_kwargs["quality"] = quality
            if fmt == "tiff":
                save_kwargs["compression"] = "tiff_deflate"
            if exif_bytes and fmt in ("jpg", "jpeg", "webp", "tiff", "png"):
                save_kwargs["exif"] = exif_bytes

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


def image_tool_transform(
    src_path: Path,
    out_path: Path,
    target_fmt: str = "png",
    quality: int = 85,
    width: Optional[int] = None,
    height: Optional[int] = None,
    preserve_aspect_ratio: bool = True,
    rotate_angle: int = 0,
    crop_box: Optional[tuple[int, int, int, int]] = None,
) -> Path:
    """Execute image compressor, resizer, cropper, rotator, or optimizer."""
    fmt = target_fmt.lower()
    pil_fmt = PILLOW_FORMAT_MAP.get(fmt)
    if not pil_fmt or fmt == "pdf":
        raise ConversionError(f"Unsupported image tool output format: {target_fmt}")

    try:
        with Image.open(src_path) as raw:
            img = ImageOps.exif_transpose(raw)
            if crop_box is not None:
                left, top, right, bottom = crop_box
                left = max(0, min(left, img.width - 1))
                top = max(0, min(top, img.height - 1))
                right = max(left + 1, min(right, img.width))
                bottom = max(top + 1, min(bottom, img.height))
                img = img.crop((left, top, right, bottom))
            if rotate_angle % 360 != 0:
                img = img.rotate(-rotate_angle, expand=True)
            img = _apply_resize(img, width, height, preserve_aspect_ratio=preserve_aspect_ratio)
            img = _prepare_mode(img, fmt, preserve_transparency=True)

            save_kwargs: dict = {}
            if fmt in ("jpg", "jpeg", "webp", "avif"):
                save_kwargs["quality"] = quality
            if fmt == "png":
                save_kwargs["optimize"] = True
            img.save(str(out_path), format=pil_fmt, **save_kwargs)

        with Image.open(out_path) as check:
            check.verify()
        return out_path
    except ConversionError:
        raise
    except Exception as e:
        raise ConversionError(f"Image tool operation failed: {e}")


def extract_image_metadata(src_path: Path) -> dict:
    """Return dimensions, format, color mode, transparency, and EXIF metadata."""
    try:
        with Image.open(src_path) as img:
            exif_data: dict[str, str] = {}
            raw_exif = img.getexif()
            if raw_exif:
                for tag_id, val in raw_exif.items():
                    tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
                    exif_data[str(tag_name)] = str(val)[:200]
            return {
                "format": img.format,
                "width": img.width,
                "height": img.height,
                "mode": img.mode,
                "has_transparency": img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info,
                "dpi": list(img.info["dpi"]) if "dpi" in img.info and isinstance(img.info["dpi"], tuple) else None,
                "exif": exif_data,
            }
    except Exception as e:
        raise ConversionError(f"Could not read image metadata: {e}")
