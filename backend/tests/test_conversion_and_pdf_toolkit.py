"""
AEROFILE Tests — Universal Conversion Engine & Advanced PDF Toolkit
"""
import csv
import io
import json
import zipfile
from PIL import Image
from pypdf import PdfReader, PdfWriter


def _img_bytes(fmt: str = "PNG", size=(100, 80), color=(22, 119, 255)) -> bytes:
    img = Image.new("RGB", size, color)
    buf = io.BytesIO()
    img.save(buf, fmt)
    return buf.getvalue()


def _pdf_bytes(pages: int = 3, title: str = "TestDoc") -> bytes:
    w = PdfWriter()
    for _ in range(pages):
        w.add_blank_page(width=612, height=792)
    w.add_metadata({"/Title": title})
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def _upload(client, files):
    r = client.post("/api/upload", files=files)
    assert r.status_code == 200, r.text
    data = r.json()
    return data["session_id"], data["files"]


def test_convert_capabilities(client):
    r = client.get("/api/convert/capabilities")
    assert r.status_code == 200
    matrix = r.json()["matrix"]
    assert "jpg" in matrix["png"]
    assert "png" in matrix["webp"]
    assert "csv" in matrix["json"]
    assert "json" in matrix["csv"]
    assert "html" in matrix["md"]
    assert "txt" in matrix["pdf"]


def test_image_conversions(client):
    sid, metas = _upload(client, [
        ("files", ("a.png", io.BytesIO(_img_bytes("PNG")), "image/png")),
        ("files", ("b.jpg", io.BytesIO(_img_bytes("JPEG")), "image/jpeg")),
        ("files", ("c.webp", io.BytesIO(_img_bytes("WEBP")), "image/webp")),
    ])
    pairs = [
        (metas[0]["file_id"], "jpg", "JPEG"),
        (metas[1]["file_id"], "png", "PNG"),
        (metas[2]["file_id"], "png", "PNG"),
        (metas[0]["file_id"], "pdf", "PDF"),
    ]
    for fid, target, expected_fmt in pairs:
        r = client.post("/api/convert", json={
            "session_id": sid, "file_id": fid, "output_format": target, "quality": 88,
        })
        assert r.status_code == 200, r.text
        dl = client.get(r.json()["download_url"])
        assert dl.status_code == 200
        if expected_fmt == "PDF":
            assert len(PdfReader(io.BytesIO(dl.content)).pages) == 1
        else:
            with Image.open(io.BytesIO(dl.content)) as im:
                assert im.format == expected_fmt


def test_data_and_text_conversions(client):
    json_bytes = json.dumps([{"name": "Aerone", "role": "Creator"}, {"name": "AEROFILE", "role": "Platform"}]).encode()
    xml_bytes = b"<project><name>AEROFILE</name><version>1.0</version></project>"
    md_bytes = b"# AEROFILE\n\nSimplifying **Every** Format.\n"
    txt_bytes = b"AEROFILE Text to PDF verification line.\nSecond line."

    sid, metas = _upload(client, [
        ("files", ("data.json", io.BytesIO(json_bytes), "application/json")),
        ("files", ("meta.xml", io.BytesIO(xml_bytes), "application/xml")),
        ("files", ("readme.md", io.BytesIO(md_bytes), "text/markdown")),
        ("files", ("note.txt", io.BytesIO(txt_bytes), "text/plain")),
    ])

    # JSON -> CSV
    r_csv = client.post("/api/convert", json={"session_id": sid, "file_id": metas[0]["file_id"], "output_format": "csv"})
    assert r_csv.status_code == 200, r_csv.text
    rows = list(csv.reader(io.StringIO(client.get(r_csv.json()["download_url"]).content.decode())))
    assert rows[0] == ["name", "role"] and len(rows) == 3

    # JSON -> XML
    r_xml = client.post("/api/convert", json={"session_id": sid, "file_id": metas[0]["file_id"], "output_format": "xml"})
    assert r_xml.status_code == 200, r_xml.text

    # XML -> JSON
    r_json = client.post("/api/convert", json={"session_id": sid, "file_id": metas[1]["file_id"], "output_format": "json"})
    assert r_json.status_code == 200, r_json.text
    parsed = json.loads(client.get(r_json.json()["download_url"]).content.decode())
    assert parsed["project"]["name"] == "AEROFILE"

    # MD -> HTML
    r_html = client.post("/api/convert", json={"session_id": sid, "file_id": metas[2]["file_id"], "output_format": "html"})
    assert r_html.status_code == 200, r_html.text
    assert "<h1>AEROFILE</h1>" in client.get(r_html.json()["download_url"]).content.decode()

    # TXT -> PDF
    r_pdf = client.post("/api/convert", json={"session_id": sid, "file_id": metas[3]["file_id"], "output_format": "pdf"})
    assert r_pdf.status_code == 200, r_pdf.text
    assert len(PdfReader(io.BytesIO(client.get(r_pdf.json()["download_url"]).content)).pages) >= 1


def test_batch_conversion_zip(client):
    sid, metas = _upload(client, [
        ("files", ("one.png", io.BytesIO(_img_bytes("PNG")), "image/png")),
        ("files", ("two.png", io.BytesIO(_img_bytes("PNG", color=(100, 200, 100))), "image/png")),
    ])
    r = client.post("/api/convert/batch", json={
        "session_id": sid,
        "items": [
            {"file_id": metas[0]["file_id"], "output_format": "webp", "quality": 85},
            {"file_id": metas[1]["file_id"], "output_format": "jpg", "quality": 85},
        ],
    })
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["completed_count"] == 2
    assert data["failed_count"] == 0
    zip_dl = client.get(data["zip_download_url"])
    assert zip_dl.status_code == 200
    with zipfile.ZipFile(io.BytesIO(zip_dl.content)) as zf:
        assert set(zf.namelist()) == {"one.webp", "two.jpg"}


def test_unsupported_conversion_rejected(client):
    sid, metas = _upload(client, [
        ("files", ("note.txt", io.BytesIO(b"hello"), "text/plain")),
    ])
    r = client.post("/api/convert", json={
        "session_id": sid, "file_id": metas[0]["file_id"], "output_format": "webp",
    })
    assert r.status_code == 422


def test_advanced_pdf_toolkit(client):
    sid, metas = _upload(client, [
        ("files", ("sample.pdf", io.BytesIO(_pdf_bytes(4, "OriginalTitle")), "application/pdf")),
    ])
    fid = metas[0]["file_id"]

    # Extract pages 1 and 3
    r_ext = client.post("/api/pdf/extract", json={"session_id": sid, "file_id": fid, "pages": [1, 3]})
    assert r_ext.status_code == 200 and r_ext.json()["page_count"] == 2

    # Reorder pages [4, 2, 1, 3]
    r_reo = client.post("/api/pdf/reorder", json={"session_id": sid, "file_id": fid, "page_order": [4, 2, 1, 3]})
    assert r_reo.status_code == 200 and r_reo.json()["page_count"] == 4

    # Duplicate page 2 -> 5 pages
    r_dup = client.post("/api/pdf/duplicate", json={"session_id": sid, "file_id": fid, "pages": [2]})
    assert r_dup.status_code == 200 and r_dup.json()["page_count"] == 5

    # Rotate page 1
    r_rot = client.post("/api/pdf/rotate", json={"session_id": sid, "file_id": fid, "pages": [1], "angle": 90})
    assert r_rot.status_code == 200 and r_rot.json()["page_count"] == 4

    # Delete page 4 -> 3 pages
    r_del = client.post("/api/pdf/delete-pages", json={"session_id": sid, "file_id": fid, "pages": [4]})
    assert r_del.status_code == 200 and r_del.json()["page_count"] == 3

    # Split at page 3 -> 2 parts + zip
    r_spl = client.post("/api/pdf/split", json={"session_id": sid, "file_id": fid, "split_at_pages": [3]})
    assert r_spl.status_code == 200 and len(r_spl.json()["parts"]) == 2
    assert client.get(r_spl.json()["zip_download_url"]).status_code == 200

    # Compress with preset
    r_cmp = client.post("/api/pdf/compress", json={"session_id": sid, "file_id": fid, "preset": "smallest", "quality": 50})
    assert r_cmp.status_code == 200

    # Page numbers
    r_num = client.post("/api/pdf/page-numbers", json={"session_id": sid, "file_id": fid, "position": "bottom_center", "start_number": 1})
    assert r_num.status_code == 200 and r_num.json()["page_count"] == 4

    # Watermark
    r_wm = client.post("/api/pdf/watermark", json={"session_id": sid, "file_id": fid, "text": "AEROFILE", "opacity": 0.3})
    assert r_wm.status_code == 200 and r_wm.json()["page_count"] == 4

    # Blank pages
    r_blk = client.post("/api/pdf/blank-pages", json={"session_id": sid, "file_id": fid, "insert_at": [2], "count": 2})
    assert r_blk.status_code == 200 and r_blk.json()["page_count"] == 6

    # Protect -> upload protected -> reject wrong password -> unlock with right password
    r_prot = client.post("/api/pdf/protect", json={"session_id": sid, "file_id": fid, "password": "secret", "allow_printing": True, "allow_copying": False})
    assert r_prot.status_code == 200
    prot_bytes = client.get(r_prot.json()["download_url"]).content
    assert PdfReader(io.BytesIO(prot_bytes)).is_encrypted

    sid2, prot_metas = _upload(client, [("files", ("locked.pdf", io.BytesIO(prot_bytes), "application/pdf"))])
    r_bad_unlock = client.post("/api/pdf/unlock", json={"session_id": sid2, "file_id": prot_metas[0]["file_id"], "password": "wrong"})
    assert r_bad_unlock.status_code == 422

    r_ok_unlock = client.post("/api/pdf/unlock", json={"session_id": sid2, "file_id": prot_metas[0]["file_id"], "password": "secret"})
    assert r_ok_unlock.status_code == 200 and r_ok_unlock.json()["page_count"] == 4

    # Metadata get & update
    r_meta_get = client.get(f"/api/pdf/metadata/{sid}/{fid}")
    assert r_meta_get.status_code == 200
    assert r_meta_get.json()["metadata"]["Title"] == "OriginalTitle"

    r_meta_upd = client.post("/api/pdf/metadata", json={"session_id": sid, "file_id": fid, "title": "UpdatedTitle", "author": "Aerone"})
    assert r_meta_upd.status_code == 200
    upd_reader = PdfReader(io.BytesIO(client.get(r_meta_upd.json()["download_url"]).content))
    assert upd_reader.metadata["/Title"] == "UpdatedTitle"
    assert upd_reader.metadata["/Author"] == "Aerone"
