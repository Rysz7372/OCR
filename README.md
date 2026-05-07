# OCR XML Microservice

A FastAPI service that accepts a document image upload, runs OCR, and returns the result as XML. Supports automatic invoice recognition and structured data extraction.

## Features

- Document image OCR with Tesseract
- Automatic invoice detection and parsing
- Structured XML output
- Polish and English language support

## Endpoints

- `GET /health` - health check
- `POST /ocr` - upload an image as multipart form data and receive XML

## Requirements

- Python 3.11+ recommended
- Tesseract OCR installed (auto-detected on Windows)

## Install

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload
```


Response:

```xml
<?xml version="1.0" encoding="utf-8"?>
<ocrResult>
  <filename>document.jpg</filename>
  <status>ok</status>
  <text>Sample text from the document...</text>
</ocrResult>
```

## Example: Invoice (UPL/JPK-FA format)

```bash
curl -X POST -F "file=@invoice.jpg" http://127.0.0.1:8000/ocr
```

Response (auto-detected as invoice, returns Polish UPL format):

```xml
<?xml version="1.0" encoding="utf-8"?>
<Faktura xmlns="http://crd.gov.pl/wzor/2023/06/29/12648/"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">

  <Naglowek>
    <KodFormularza kodSystemowy="FA (2)" wersjaSchemy="1-0E">FA</KodFormularza>
    <WariantFormularza>2</WariantFormularza>
    <DataWytworzeniaFa>2025-05-07T10:30:00</DataWytworzeniaFa>
    <SystemInfo>OCRService v1.0</SystemInfo>
  </Naglowek>

  <Podmiot1>
    <DaneIdentyfikacyjne>
      <NIP>1234567890</NIP>
      <Nazwa>Firma ABC Sp. z o.o.</Nazwa>
    </DaneIdentyfikacyjne>
    <Adres>
      <KodKraju>PL</KodKraju>
      <AdresL1>ul. Przykładowa 1</AdresL1>
      <AdresL2>00-001 Warszawa</AdresL2>
    </Adres>
  </Podmiot1>

  <Podmiot2>
    <DaneIdentyfikacyjne>
      <NIP>0987654321</NIP>
      <Nazwa>Klient XYZ S.A.</Nazwa>
    </DaneIdentyfikacyjne>
    <Adres>
      <KodKraju>PL</KodKraju>
      <AdresL1>ul. Nabywcy 5</AdresL1>
      <AdresL2>15-001 Białystok</AdresL2>
    </Adres>
  </Podmiot2>

  <Fa>
    <KodWaluty>PLN</KodWaluty>
    <P_1>2025-05-07</P_1>
    <P_2>FV/2025/05/001</P_2>
    <P_6>2025-05-07</P_6>

    <FaWiersz>
      <NrWierszaFa>1</NrWierszaFa>
      <P_7>Usługa programistyczna</P_7>
      <P_8A>godz.</P_8A>
      <P_8B>10</P_8B>
      <P_9A>100.00</P_9A>
      <P_11>1000.00</P_11>
      <P_12>23</P_12>
    </FaWiersz>

    <P_13_1>1000.00</P_13_1>
    <P_14_1>230.00</P_14_1>
    <P_15>1230.00</P_15>

    <Platnosc>
      <TerminPlatnosci>
        <Termin>2025-05-21</Termin>
      </TerminPlatnosci>
      <FormaPlatnosci>6</FormaPlatnosci>
      <NrRachunku>PL12345678901234567890123456</NrRachunku>
    </Platnosc>
  </Fa>

</Faktura>
```
