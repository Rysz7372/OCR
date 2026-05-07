from __future__ import annotations

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import Response

from app.ocr import OCRError, extract_text_from_image
from app.xml_response import build_ocr_xml, build_invoice_xml

app = FastAPI(title="OCR XML Microservice", version="1.0.0")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ocr")
async def ocr(file: UploadFile = File(...)) -> Response:
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file must be an image")

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    try:
        result = extract_text_from_image(image_bytes)

        if result.invoice_data:
            xml = build_invoice_xml(
                filename=file.filename or "uploaded-image",
                status=result.status,
                invoice=result.invoice_data,
            )
        else:
            xml = build_ocr_xml(
                filename=file.filename or "uploaded-image",
                status=result.status,
                text=result.text,
            )

        return Response(content=xml, media_type="application/xml")
    except OCRError as exc:
        xml = build_ocr_xml(
            filename=file.filename or "uploaded-image",
            status="error",
            text="",
            error=str(exc),
        )
        return Response(content=xml, media_type="application/xml", status_code=500)
