"""
AEROFILE — Archive Converter
Real archive conversion using Python standard library (zipfile, tarfile, gzip).
Supports ZIP <-> TAR <-> GZ (.tar.gz) and archive inspection without external dependencies.
"""
import gzip
import io
import tarfile
import zipfile
from pathlib import Path

from app.utils.exceptions import ConversionError

ARCHIVE_EXTENSIONS = {"zip", "tar", "gz"}


def convert_archive(src_path: Path, src_type: str, target_fmt: str, out_path: Path) -> Path:
    src = src_type.lower()
    tgt = target_fmt.lower()
    if src == tgt:
        raise ConversionError("Source and target archive formats are identical.")

    entries: list[tuple[str, bytes]] = []
    try:
        if src == "zip":
            with zipfile.ZipFile(src_path, "r") as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    safe_name = info.filename.lstrip("/\\")
                    if ".." in Path(safe_name).parts:
                        continue
                    entries.append((safe_name, zf.read(info.filename)))
        elif src in ("tar", "gz"):
            mode = "r:gz" if src == "gz" else "r:"
            try:
                with tarfile.open(src_path, mode) as tf:
                    for member in tf.getmembers():
                        if not member.isfile():
                            continue
                        safe_name = member.name.lstrip("/\\")
                        if ".." in Path(safe_name).parts:
                            continue
                        f = tf.extractfile(member)
                        if f is not None:
                            entries.append((safe_name, f.read()))
            except tarfile.ReadError:
                if src == "gz":
                    # Single-file gzip stream (not tar.gz)
                    with gzip.open(src_path, "rb") as gf:
                        inner_name = src_path.stem or "extracted_file"
                        entries.append((inner_name, gf.read()))
                else:
                    raise
        else:
            raise ConversionError(f"Unsupported source archive format: {src}")

        if not entries:
            raise ConversionError("Source archive contains no extractable files.")

        if tgt == "zip":
            with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for name, data in entries:
                    zf.writestr(name, data)
        elif tgt in ("tar", "gz"):
            mode = "w:gz" if tgt == "gz" else "w"
            with tarfile.open(out_path, mode) as tf:
                for name, data in entries:
                    ti = tarfile.TarInfo(name=name)
                    ti.size = len(data)
                    tf.addfile(ti, io.BytesIO(data))
        else:
            raise ConversionError(f"Unsupported target archive format: {tgt}")

        return out_path
    except ConversionError:
        raise
    except Exception as e:
        raise ConversionError(f"Archive conversion ({src.upper()} -> {tgt.upper()}) failed: {e}")


def list_archive_entries(src_path: Path, src_type: str) -> list[dict]:
    """Inspect archive contents without extracting to disk."""
    src = src_type.lower()
    items: list[dict] = []
    if src == "zip":
        with zipfile.ZipFile(src_path, "r") as zf:
            for info in zf.infolist():
                if not info.is_dir():
                    items.append({"name": info.filename, "size_bytes": info.file_size})
    elif src in ("tar", "gz"):
        mode = "r:gz" if src == "gz" else "r:"
        with tarfile.open(src_path, mode) as tf:
            for m in tf.getmembers():
                if m.isfile():
                    items.append({"name": m.name, "size_bytes": m.size})
    return items
