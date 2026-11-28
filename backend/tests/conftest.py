"""
AEROFILE Tests — conftest.py
"""
import pytest
import asyncio
from pathlib import Path
from fastapi.testclient import TestClient
import io

from app.main import app

@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c

@pytest.fixture
def sample_txt(tmp_path):
    p = tmp_path / "sample.txt"
    p.write_text("Hello from AEROFILE test!\nLine two.\nLine three.\n", encoding="utf-8")
    return p

@pytest.fixture
def sample_png(tmp_path):
    from PIL import Image
    import io
    img = Image.new("RGB", (200, 200), color=(30, 60, 120))
    p = tmp_path / "sample.png"
    img.save(str(p), "PNG")
    return p

@pytest.fixture
def sample_jpg(tmp_path):
    from PIL import Image
    img = Image.new("RGB", (300, 200), color=(120, 60, 30))
    p = tmp_path / "sample.jpg"
    img.save(str(p), "JPEG", quality=90)
    return p
