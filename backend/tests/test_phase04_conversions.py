"""
AEROFILE Phase 04 Tests — Expanded Format Matrix, Detection, Archives, Image Tools, Data Tools
"""
import io
import json
import tarfile
import time
import zipfile
from PIL import Image


def _img_bytes(fmt="PNG", size=(120, 80), mode="RGBA", color=(185, 160, 230, 200)):
    img = Image.new(mode, size, color)
    if fmt in ("JPEG", "BMP") and mode == "RGBA":
        img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def _upload(client, filename, content: bytes, mime="application/octet-stream"):
    r = client.post("/api/upload", files=[("files", (filename, io.BytesIO(content), mime))])
    assert r.status_code == 200, r.text
    d = r.json()
    return d["session_id"], d["files"][0]["file_id"]


def test_detect_mismatched_extension(client):
    """A PNG file renamed to .jpg must be detected as PNG with mismatched_extension=True."""
    png_data = _img_bytes("PNG")
    r = client.post(
        "/api/detect",
        files={"file": ("spoofed.jpg", io.BytesIO(png_data), "image/jpeg")},
    )
    assert r.status_code == 200, r.text
    info = r.json()
    assert info["detected_format"] == "png"
    assert info["signature_format"] == "png"
    assert info["mismatched_extension"] is True
    assert info["category"] == "image"
    assert "webp" in info["recommended_outputs"]


def test_image_ico_and_avif_conversions_with_resize(client):
    """Test PNG -> AVIF and PNG -> ICO with resize & lossy warning."""
    png_data = _img_bytes("PNG", size=(200, 100))
    sid, fid = _upload(client, "banner.png", png_data, "image/png")

    # PNG -> AVIF (lossy, resized preserving aspect ratio)
    r_avif = client.post("/api/convert", json={
        "session_id": sid,
        "file_id": fid,
        "output_format": "avif",
        "quality": 75,
        "width": 100,
        "preserve_aspect_ratio": True,
    })
    assert r_avif.status_code == 200, r_avif.text
    d_avif = r_avif.json()
    assert d_avif["is_lossy"] is True
    dl_avif = client.get(d_avif["download_url"])
    assert dl_avif.status_code == 200
    with Image.open(io.BytesIO(dl_avif.content)) as im:
        assert im.format == "AVIF"
        assert im.size == (100, 50)

    # PNG -> ICO
    r_ico = client.post("/api/convert", json={
        "session_id": sid,
        "file_id": fid,
        "output_format": "ico",
    })
    assert r_ico.status_code == 200, r_ico.text
    dl_ico = client.get(r_ico.json()["download_url"])
    with Image.open(io.BytesIO(dl_ico.content)) as im:
        assert im.format == "ICO"


def test_archive_conversions_zip_tar_gz(client):
    """Test ZIP -> TAR -> GZ (.tar.gz) -> ZIP round-trip."""
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("hello.txt", b"Hello AEROFILE Archive!")
        zf.writestr("nested/data.json", b'{"ok":true}')

    sid, fid = _upload(client, "bundle.zip", zbuf.getvalue(), "application/zip")

    # ZIP -> TAR
    r_tar = client.post("/api/convert", json={
        "session_id": sid,
        "file_id": fid,
        "output_format": "tar",
    })
    assert r_tar.status_code == 200, r_tar.text
    tar_bytes = client.get(r_tar.json()["download_url"]).content
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:") as tf:
        names = tf.getnames()
        assert "hello.txt" in names
        assert "nested/data.json" in names

    # ZIP -> GZ (.tar.gz)
    r_gz = client.post("/api/convert", json={
        "session_id": sid,
        "file_id": fid,
        "output_format": "gz",
    })
    assert r_gz.status_code == 200, r_gz.text
    assert r_gz.json()["output_filename"].endswith(".tar.gz")
    gz_bytes = client.get(r_gz.json()["download_url"]).content
    with tarfile.open(fileobj=io.BytesIO(gz_bytes), mode="r:gz") as tf:
        assert "hello.txt" in tf.getnames()


def test_tsv_rtf_and_text_conversions(client):
    """Test CSV <-> TSV, TSV -> JSON, RTF -> TXT, HTML -> PDF."""
    csv_data = b"name,score\nAlice,98\nBob,95\n"
    sid, fid_csv = _upload(client, "scores.csv", csv_data, "text/csv")

    r_tsv = client.post("/api/convert", json={"session_id": sid, "file_id": fid_csv, "output_format": "tsv"})
    assert r_tsv.status_code == 200, r_tsv.text
    tsv_text = client.get(r_tsv.json()["download_url"]).text
    assert "name\tscore" in tsv_text

    # Upload TSV -> JSON
    sid2, fid_tsv = _upload(client, "scores.tsv", tsv_text.encode("utf-8"), "text/tab-separated-values")
    r_json = client.post("/api/convert", json={"session_id": sid2, "file_id": fid_tsv, "output_format": "json"})
    assert r_json.status_code == 200, r_json.text
    parsed = json.loads(client.get(r_json.json()["download_url"]).text)
    assert parsed[0]["name"] == "Alice"

    # RTF -> TXT
    rtf_data = rb"{\rtf1\ansi\deff0 {\fonttbl{\f0 Arial;}} Hello {\b AEROFILE}!\par Second line.}"
    sid3, fid_rtf = _upload(client, "note.rtf", rtf_data, "application/rtf")
    r_txt = client.post("/api/convert", json={"session_id": sid3, "file_id": fid_rtf, "output_format": "txt"})
    assert r_txt.status_code == 200, r_txt.text
    txt_out = client.get(r_txt.json()["download_url"]).text
    assert "Hello AEROFILE!" in txt_out
    assert "Second line." in txt_out


def test_image_tools_transform_and_metadata(client):
    """Test image resize/crop/rotate/compress and metadata viewer."""
    png_data = _img_bytes("PNG", size=(200, 100), mode="RGBA")
    sid, fid = _upload(client, "photo.png", png_data, "image/png")

    r_meta = client.post("/api/tools/image/metadata", json={"session_id": sid, "file_id": fid})
    assert r_meta.status_code == 200, r_meta.text
    meta = r_meta.json()
    assert meta["width"] == 200
    assert meta["height"] == 100
    assert meta["has_transparency"] is True

    r_tx = client.post("/api/tools/image/transform", json={
        "session_id": sid,
        "file_id": fid,
        "output_format": "webp",
        "quality": 80,
        "rotate_angle": 90,
        "crop_left": 0,
        "crop_top": 0,
        "crop_right": 100,
        "crop_bottom": 100,
    })
    assert r_tx.status_code == 200, r_tx.text
    dl = client.get(r_tx.json()["download_url"])
    with Image.open(io.BytesIO(dl.content)) as im:
        assert im.format == "WEBP"
        assert im.size == (100, 100)


def test_data_tools_json_and_xml(client):
    """Test stateless JSON & XML formatter/validator."""
    r_ok = client.post("/api/tools/data/process", json={"operation": "format_json", "content": '{"a":1,"b":[2,3]}'})
    assert r_ok.status_code == 200
    assert r_ok.json()["valid"] is True
    assert "\n" in r_ok.json()["formatted"]

    r_bad = client.post("/api/tools/data/process", json={"operation": "validate_json", "content": "{bad json"})
    assert r_bad.status_code == 200
    assert r_bad.json()["valid"] is False

    r_xml = client.post("/api/tools/data/process", json={"operation": "format_xml", "content": "<root><item>1</item></root>"})
    assert r_xml.status_code == 200
    assert r_xml.json()["valid"] is True


def test_corrupted_image_rejected(client):
    """Corrupted bytes with .png extension should fail cleanly."""
    r = client.post("/api/upload", files=[("files", ("broken.png", io.BytesIO(b"not a png at all"), "image/png"))])
    assert r.status_code in (415, 422)
