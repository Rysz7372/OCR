from __future__ import annotations

import os
import shutil
from pathlib import Path
from dataclasses import dataclass, field
from io import BytesIO

from PIL import Image
import pytesseract

from app.invoice_parser import InvoiceData, parse_invoice_text


@dataclass(slots=True)
class OCRResult:
    text: str
    status: str = "ok"
    error: str | None = None
    invoice_data: InvoiceData | None = None


class OCRError(RuntimeError):
    pass


def _configure_tesseract_path() -> None:
    env_path = os.environ.get("TESSERACT_CMD")
    if env_path:
        pytesseract.pytesseract.tesseract_cmd = env_path
        return

    current_cmd = getattr(pytesseract.pytesseract, "tesseract_cmd", "tesseract")
    if current_cmd and shutil.which(current_cmd):
        return

    default_path = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
    if default_path.exists():
        pytesseract.pytesseract.tesseract_cmd = str(default_path)

    project_tessdata = Path(__file__).parent.parent / "tessdata"
    if project_tessdata.exists():
        os.environ["TESSDATA_PREFIX"] = str(project_tessdata)


def _is_likely_invoice(text: str) -> bool:
    invoice_keywords = ["invoice", "faktura", "fv", "rachunek", "receipt", "bill", "total", "razem", "amount", "kwota"]
    text_lower = text.lower()
    return sum(1 for kw in invoice_keywords if kw in text_lower) >= 2


def extract_text_from_image(image_bytes: bytes) -> OCRResult:
    try:
        _configure_tesseract_path()
        image = Image.open(BytesIO(image_bytes))
        extracted_text = pytesseract.image_to_string(image, lang="eng+pol")
        extracted_text = extracted_text.strip()

        # Always attempt to parse invoice-like data from the extracted text.
        # Previously we required >=2 invoice keywords which could miss some invoices
        # when OCR misreads headers; instead, parse and decide based on parsed fields.
        invoice_data = parse_invoice_text(extracted_text)

        # Determine whether to treat as invoice based on parser output
        has_invoice_fields = any([
            bool(invoice_data.invoice_number),
            bool(invoice_data.vendor and invoice_data.vendor.nip),
            bool(invoice_data.buyer and invoice_data.buyer.nip),
            bool(invoice_data.line_items),
            bool(invoice_data.total_gross),
        ])

        if not has_invoice_fields:
            # Fallback to keyword heuristic if parser didn't find fields
            if not _is_likely_invoice(extracted_text):
                invoice_data = None

        return OCRResult(text=extracted_text, invoice_data=invoice_data)
    except pytesseract.TesseractNotFoundError as exc:
        raise OCRError("Tesseract OCR is not installed or not available on PATH") from exc
    except Exception as exc:  # noqa: BLE001
        raise OCRError(f"Unable to process image: {exc}") from exc
