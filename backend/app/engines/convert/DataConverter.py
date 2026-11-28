"""
AEROFILE — Text, Data & PDF Text Converter
Handles JSON <-> CSV, XML <-> JSON, Markdown <-> HTML, HTML -> TXT,
TXT/MD -> PDF (via Pillow), and PDF -> TXT (via pypdf).
"""
import csv
import html
import io
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader

from app.utils.exceptions import ConversionError


def _read_text(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ConversionError(f"Could not decode text file '{path.name}'.")


def text_to_pdf(src_path: Path, out_path: Path) -> Path:
    """Render plain text or markdown into a clean multi-page A4 PDF."""
    content = _read_text(src_path)
    lines = content.splitlines() or [""]

    page_w, page_h = 1240, 1754  # A4 at 150 DPI
    margin_x, margin_y = 90, 90
    line_h = 26
    max_chars = 88

    wrapped: list[str] = []
    for line in lines:
        if not line:
            wrapped.append("")
            continue
        while len(line) > max_chars:
            wrapped.append(line[:max_chars])
            line = line[max_chars:]
        wrapped.append(line)

    lines_per_page = (page_h - 2 * margin_y) // line_h
    pages: list[Image.Image] = []
    font = ImageFont.load_default()

    for start in range(0, max(1, len(wrapped)), lines_per_page):
        chunk = wrapped[start:start + lines_per_page]
        img = Image.new("RGB", (page_w, page_h), (255, 255, 255))
        draw = ImageDraw.Draw(img)
        y = margin_y
        for ln in chunk:
            draw.text((margin_x, y), ln, fill=(20, 24, 34), font=font)
            y += line_h
        pages.append(img)

    try:
        pages[0].save(str(out_path), format="PDF", save_all=True, append_images=pages[1:], resolution=150.0)
    finally:
        for p in pages:
            p.close()

    reader = PdfReader(str(out_path))
    if len(reader.pages) < 1:
        raise ConversionError("Generated PDF has 0 pages.")
    return out_path


def pdf_to_txt(src_path: Path, out_path: Path) -> Path:
    reader = PdfReader(str(src_path))
    if reader.is_encrypted:
        raise ConversionError("PDF is password-protected and cannot be extracted without unlocking.")
    parts = []
    for idx, page in enumerate(reader.pages, start=1):
        txt = page.extract_text() or ""
        parts.append(f"--- Page {idx} ---\n{txt.strip()}")
    out_path.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    return out_path


def json_to_csv(src_path: Path, out_path: Path) -> Path:
    data = json.loads(_read_text(src_path))
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
        raise ConversionError("JSON must be an object or array of objects to convert to CSV.")
    if not data:
        raise ConversionError("JSON array is empty.")

    headers: list[str] = []
    seen = set()
    for row in data:
        for k in row.keys():
            ks = str(k)
            if ks not in seen:
                seen.add(ks)
                headers.append(ks)

    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        for row in data:
            writer.writerow({str(k): (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in row.items()})
    return out_path


def csv_to_json(src_path: Path, out_path: Path) -> Path:
    text = _read_text(src_path)
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    out_path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_path


def _elem_to_dict(elem: ET.Element):
    children = list(elem)
    if not children and not elem.attrib:
        return (elem.text or "").strip()
    result: dict = {}
    if elem.attrib:
        result["@attributes"] = dict(elem.attrib)
    if elem.text and elem.text.strip():
        result["#text"] = elem.text.strip()
    for child in children:
        val = _elem_to_dict(child)
        if child.tag in result:
            if not isinstance(result[child.tag], list):
                result[child.tag] = [result[child.tag]]
            result[child.tag].append(val)
        else:
            result[child.tag] = val
    return result


def xml_to_json(src_path: Path, out_path: Path) -> Path:
    try:
        root = ET.fromstring(_read_text(src_path))
    except ET.ParseError as e:
        raise ConversionError(f"Invalid XML file: {e}")
    payload = {root.tag: _elem_to_dict(root)}
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_path


def _dict_to_xml(tag: str, val) -> ET.Element:
    safe_tag = re.sub(r"[^A-Za-z0-9_.-]", "_", str(tag)) or "item"
    elem = ET.Element(safe_tag)
    if isinstance(val, dict):
        for k, v in val.items():
            if k == "@attributes" and isinstance(v, dict):
                for ak, av in v.items():
                    elem.set(str(ak), str(av))
            elif k == "#text":
                elem.text = str(v)
            elif isinstance(v, list):
                for item in v:
                    elem.append(_dict_to_xml(k, item))
            else:
                elem.append(_dict_to_xml(k, v))
    elif isinstance(val, list):
        for item in val:
            elem.append(_dict_to_xml("item", item))
    else:
        elem.text = "" if val is None else str(val)
    return elem


def json_to_xml(src_path: Path, out_path: Path) -> Path:
    try:
        data = json.loads(_read_text(src_path))
    except json.JSONDecodeError as e:
        raise ConversionError(f"Invalid JSON file: {e}")

    if isinstance(data, dict) and len(data) == 1:
        root_tag, root_val = next(iter(data.items()))
        root = _dict_to_xml(root_tag, root_val)
    else:
        root = _dict_to_xml("root", data)

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(str(out_path), encoding="utf-8", xml_declaration=True)
    return out_path


def markdown_to_html(src_path: Path, out_path: Path) -> Path:
    md = _read_text(src_path)
    html_lines = [
        "<!DOCTYPE html>",
        "<html lang=\"en\"><head><meta charset=\"utf-8\"><title>Converted Document</title></head><body>",
    ]
    for raw_line in md.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("### "):
            html_lines.append(f"<h3>{html.escape(line[4:])}</h3>")
        elif line.startswith("## "):
            html_lines.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("# "):
            html_lines.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("- ") or line.startswith("* "):
            html_lines.append(f"<li>{html.escape(line[2:])}</li>")
        else:
            escaped = html.escape(line)
            escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
            escaped = re.sub(r"\*(.+?)\*", r"<em>\1</em>", escaped)
            escaped = re.sub(r"`(.+?)`", r"<code>\1</code>", escaped)
            html_lines.append(f"<p>{escaped}</p>")
    html_lines.append("</body></html>")
    out_path.write_text("\n".join(html_lines), encoding="utf-8")
    return out_path


def html_to_markdown(src_path: Path, out_path: Path) -> Path:
    raw = _read_text(src_path)
    text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", "", raw, flags=re.IGNORECASE)
    text = re.sub(r"<h1[^>]*>(.*?)</h1>", r"\n# \1\n", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<h2[^>]*>(.*?)</h2>", r"\n## \1\n", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<h3[^>]*>(.*?)</h3>", r"\n### \1\n", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<li[^>]*>(.*?)</li>", r"\n- \1", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<strong[^>]*>(.*?)</strong>|<b[^>]*>(.*?)</b>", r"**\1\2**", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<em[^>]*>(.*?)</em>|<i[^>]*>(.*?)</i>", r"*\1\2*", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<code[^>]*>(.*?)</code>", r"`\1`", text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<br\s*/?>|</p>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    cleaned = "\n".join(ln.rstrip() for ln in text.splitlines()).strip() + "\n"
    out_path.write_text(cleaned, encoding="utf-8")
    return out_path


def html_to_txt(src_path: Path, out_path: Path) -> Path:
    raw = _read_text(src_path)
    text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", "", raw, flags=re.IGNORECASE)
    text = re.sub(r"<br\s*/?>|</p>|</h[1-6]>|</li>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    cleaned = "\n".join(ln.strip() for ln in text.splitlines() if ln.strip()) + "\n"
    out_path.write_text(cleaned, encoding="utf-8")
    return out_path


def html_to_pdf(src_path: Path, out_path: Path) -> Path:
    """Convert HTML into clean plain-text PDF when headless browser/LibreOffice is unavailable."""
    tmp_txt = out_path.with_suffix(".tmp.txt")
    try:
        html_to_txt(src_path, tmp_txt)
        return text_to_pdf(tmp_txt, out_path)
    finally:
        if tmp_txt.exists():
            tmp_txt.unlink()


def txt_to_markdown(src_path: Path, out_path: Path) -> Path:
    text = _read_text(src_path)
    out_path.write_text(text.rstrip() + "\n", encoding="utf-8")
    return out_path


def txt_to_html(src_path: Path, out_path: Path) -> Path:
    text = _read_text(src_path)
    paragraphs = [f"<p>{html.escape(ln)}</p>" if ln.strip() else "<br />" for ln in text.splitlines()]
    body = "\n".join(paragraphs)
    doc = (
        "<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<title>Converted Text</title></head><body>\n"
        f"{body}\n</body></html>\n"
    )
    out_path.write_text(doc, encoding="utf-8")
    return out_path


def markdown_to_txt(src_path: Path, out_path: Path) -> Path:
    md = _read_text(src_path)
    txt = re.sub(r"^#{1,6}\s+", "", md, flags=re.MULTILINE)
    txt = re.sub(r"\*\*(.+?)\*\*|\*(.+?)\*|`(.+?)`", r"\1\2\3", txt)
    txt = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", txt)
    out_path.write_text(txt.strip() + "\n", encoding="utf-8")
    return out_path


def rtf_to_txt(src_path: Path, out_path: Path) -> Path:
    """Extract readable plain text from an RTF document using pure Python."""
    raw = _read_text(src_path)
    if not raw.lstrip().startswith("{\\rtf"):
        raise ConversionError("Invalid RTF file header.")
    # Remove RTF groups like {\fonttbl...}, {\colortbl...}, {\info...}
    cleaned = re.sub(r"\{\\(?:fonttbl|colortbl|stylesheet|info|pict|object)[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", "", raw)
    cleaned = cleaned.replace("\\par", "\n").replace("\\line", "\n").replace("\\tab", "\t")
    cleaned = re.sub(r"\\'([0-9a-fA-F]{2})", lambda m: bytes.fromhex(m.group(1)).decode("latin-1", errors="ignore"), cleaned)
    cleaned = re.sub(r"\\[a-zA-Z]+-?\d* ?", "", cleaned)
    cleaned = cleaned.replace("{", "").replace("}", "")
    lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path


def _read_delimited(src_path: Path, delimiter: str) -> list[dict]:
    text = _read_text(src_path)
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    return list(reader)


def csv_to_tsv(src_path: Path, out_path: Path) -> Path:
    text = _read_text(src_path)
    rows = list(csv.reader(io.StringIO(text)))
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerows(rows)
    return out_path


def tsv_to_csv(src_path: Path, out_path: Path) -> Path:
    text = _read_text(src_path)
    rows = list(csv.reader(io.StringIO(text), delimiter="\t"))
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(rows)
    return out_path


def tsv_to_json(src_path: Path, out_path: Path) -> Path:
    rows = _read_delimited(src_path, "\t")
    out_path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_path


def json_to_tsv(src_path: Path, out_path: Path) -> Path:
    data = json.loads(_read_text(src_path))
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data) or not data:
        raise ConversionError("JSON must be an object or non-empty array of objects to convert to TSV.")
    headers: list[str] = []
    seen: set[str] = set()
    for row in data:
        for k in row.keys():
            ks = str(k)
            if ks not in seen:
                seen.add(ks)
                headers.append(ks)
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers, delimiter="\t", extrasaction="ignore")
        writer.writeheader()
        for row in data:
            writer.writerow({str(k): (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in row.items()})
    return out_path


def format_json_text(raw: str, indent: int = 2) -> dict:
    try:
        parsed = json.loads(raw)
        formatted = json.dumps(parsed, indent=indent, ensure_ascii=False)
        return {"valid": True, "formatted": formatted, "error": None}
    except json.JSONDecodeError as e:
        return {"valid": False, "formatted": None, "error": f"Line {e.lineno}, Col {e.colno}: {e.msg}"}


def format_xml_text(raw: str) -> dict:
    try:
        root = ET.fromstring(raw)
        ET.indent(root, space="  ")
        formatted = ET.tostring(root, encoding="unicode")
        return {"valid": True, "formatted": formatted, "error": None}
    except ET.ParseError as e:
        return {"valid": False, "formatted": None, "error": str(e)}
