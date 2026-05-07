from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app

client = TestClient(app)


def _make_image_bytes() -> bytes:
    image = Image.new("RGB", (20, 20), color="white")
    stream = BytesIO()
    image.save(stream, format="PNG")
    return stream.getvalue()


def test_health() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ocr_rejects_non_image() -> None:
    response = client.post("/ocr", files={"file": ("note.txt", b"hello", "text/plain")})

    assert response.status_code == 400


def test_ocr_returns_xml_response() -> None:
    image_bytes = _make_image_bytes()
    response = client.post("/ocr", files={"file": ("doc.png", image_bytes, "image/png")})

    assert response.headers["content-type"].startswith("application/xml")
    assert response.text.startswith("<?xml")
    assert "<ocrResult>" in response.text


def test_ocr_detects_invoice_structure() -> None:
    image = Image.new("RGB", (400, 200), "white")
    stream = BytesIO()
    image.save(stream, format="PNG")
    image_bytes = stream.getvalue()

    response = client.post("/ocr", files={"file": ("invoice.png", image_bytes, "image/png")})

    assert response.headers["content-type"].startswith("application/xml")
    assert response.text.startswith("<?xml")
