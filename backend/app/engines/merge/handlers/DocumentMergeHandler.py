"""
AEROFILE — Document Merge Handler
Handles TXT and RTF natively (always available), and DOCX when python-docx is installed.
"""
import importlib.util
from pathlib import Path
from typing import Optional

from app.engines.merge.base import (
    BaseMergeHandler,
    MergeFileItem,
    MergeOptions,
    MergeResult,
    ValidationReport,
)
from app.utils.exceptions import ConversionError


def _has_docx() -> bool:
    return importlib.util.find_spec("docx") is not None


def _read_text_with_fallback(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ConversionError(f"Could not decode text file '{path.name}'.")


def _extract_rtf_body(rtf_text: str) -> tuple[str, str]:
    """
    Split a valid RTF document into (header_before_first_content, body_without_outer_braces).
    Preserves RTF formatting groups safely.
    """
    stripped = rtf_text.strip()
    if not stripped.startswith("{\\rtf"):
        raise ConversionError("Invalid RTF header.")
    if not stripped.endswith("}"):
        raise ConversionError("Truncated or malformed RTF document (missing closing brace).")

    # Verify balanced braces
    depth = 0
    for ch in stripped:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                raise ConversionError("Malformed RTF braces.")
    if depth != 0:
        raise ConversionError("Unbalanced RTF braces.")

    # Find end of header tables (\fonttbl, \colortbl, \stylesheet, \info)
    inner = stripped[1:-1]  # strip outer { and }
    pos = 0
    n = len(inner)
    # Skip \rtf1 ... control words and top-level header groups
    while pos < n:
        if inner[pos] == "{":
            # Check if this group is a known header table
            lookahead = inner[pos:pos + 24]
            if any(
                lookahead.startswith(prefix)
                for prefix in ("{\\fonttbl", "{\\colortbl", "{\\stylesheet", "{\\info", "{\\*\\")
            ):
                d = 0
                while pos < n:
                    if inner[pos] == "{":
                        d += 1
                    elif inner[pos] == "}":
                        d -= 1
                        if d == 0:
                            pos += 1
                            break
                    pos += 1
                continue
            break
        elif inner[pos] in ("\\", "\r", "\n", " "):
            if inner[pos] == "\\":
                # consume control word
                pos += 1
                while pos < n and (inner[pos].isalnum() or inner[pos] == "-"):
                    pos += 1
                if pos < n and inner[pos] == " ":
                    pos += 1
            else:
                pos += 1
        else:
            break

    return inner[:pos], inner[pos:]


class DocumentMergeHandler(BaseMergeHandler):
    name = "document"
    category = "documents"
    supported_input_types = {"txt", "rtf"} | ({"docx"} if _has_docx() else set())
    supported_output_formats = ["txt", "rtf"] + (["docx"] if _has_docx() else [])

    @classmethod
    def available_input_types(cls) -> set[str]:
        types = {"txt", "rtf"}
        if _has_docx():
            types.add("docx")
        return types

    def can_handle(self, files: list[MergeFileItem], output_format: Optional[str] = None) -> bool:
        if not files:
            return False
        types = {f.detected_type.lower() for f in files}
        if not (types <= self.available_input_types()):
            return False
        # Require homogeneous document types for format-preserving merge
        return len(types) == 1

    def validate(self, files: list[MergeFileItem], options: MergeOptions) -> ValidationReport:
        errors: list[str] = []
        warnings: list[str] = []
        types = {f.detected_type.lower() for f in files}

        if len(types) > 1:
            errors.append(
                f"DocumentMergeHandler requires matching document formats; got {sorted(types)}."
            )
            return ValidationReport(valid=False, errors=errors, handler_name=self.name)

        doc_type = next(iter(types))
        if doc_type == "docx" and not _has_docx():
            errors.append("DOCX merging requires 'python-docx', which is not installed on this server.")

        for item in files:
            if doc_type == "txt":
                try:
                    _read_text_with_fallback(item.path)
                except Exception as e:
                    errors.append(f"TXT '{item.original_name}' cannot be read: {e}")
            elif doc_type == "rtf":
                try:
                    content = _read_text_with_fallback(item.path)
                    _extract_rtf_body(content)
                except Exception as e:
                    errors.append(f"RTF '{item.original_name}' is invalid: {e}")
            elif doc_type == "docx" and _has_docx():
                try:
                    import docx
                    docx.Document(str(item.path))
                except Exception as e:
                    errors.append(f"DOCX '{item.original_name}' is corrupted or unreadable: {e}")

        return ValidationReport(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            handler_name=self.name,
            recommended_output_format=doc_type,
            supported_output_formats=[doc_type],
        )

    def merge(
        self,
        files: list[MergeFileItem],
        options: MergeOptions,
        output_dir: Path,
        job_id: str,
    ) -> MergeResult:
        doc_type = files[0].detected_type.lower()

        if doc_type == "txt":
            out_filename = "merged.txt"
            out_path = output_dir / out_filename
            parts = []
            for item in files:
                text = _read_text_with_fallback(item.path).rstrip("\r\n")
                if options.add_section_breaks:
                    parts.append(f"===== {item.original_name} =====\n{text}")
                else:
                    parts.append(text)
            merged_text = "\n\n".join(parts) + "\n"
            out_path.write_text(merged_text, encoding="utf-8")
            # Verify readable
            _ = out_path.read_text(encoding="utf-8")
            return MergeResult(
                job_id=job_id,
                output_path=out_path,
                output_filename=out_filename,
                output_format="txt",
                size_bytes=out_path.stat().st_size,
                metadata={"file_count": len(files), "encoding": "utf-8"},
            )

        if doc_type == "rtf":
            out_filename = "merged.rtf"
            out_path = output_dir / out_filename
            header = ""
            bodies: list[str] = []
            for idx, item in enumerate(files):
                content = _read_text_with_fallback(item.path)
                hdr, body = _extract_rtf_body(content)
                if idx == 0:
                    header = hdr
                bodies.append(body.strip())

            separator = "\\par\\page " if options.add_section_breaks else "\\par "
            merged_rtf = "{" + header + separator.join(bodies) + "}"
            out_path.write_text(merged_rtf, encoding="utf-8")
            # Verify valid RTF
            _extract_rtf_body(out_path.read_text(encoding="utf-8"))
            return MergeResult(
                job_id=job_id,
                output_path=out_path,
                output_filename=out_filename,
                output_format="rtf",
                size_bytes=out_path.stat().st_size,
                metadata={"file_count": len(files)},
            )

        if doc_type == "docx" and _has_docx():
            import docx
            from copy import deepcopy

            out_filename = "merged.docx"
            out_path = output_dir / out_filename
            master = docx.Document(str(files[0].path))
            for item in files[1:]:
                if options.add_section_breaks:
                    master.add_page_break()
                sub = docx.Document(str(item.path))
                for element in sub.element.body:
                    if element.tag.endswith("sectPr"):
                        continue
                    master.element.body.append(deepcopy(element))
            master.save(str(out_path))
            # Verify reopenable
            docx.Document(str(out_path))
            return MergeResult(
                job_id=job_id,
                output_path=out_path,
                output_filename=out_filename,
                output_format="docx",
                size_bytes=out_path.stat().st_size,
                metadata={"file_count": len(files)},
            )

        raise ConversionError(f"Document type '{doc_type}' is not available on this server.")
