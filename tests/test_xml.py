from app.xml_response import build_ocr_xml, build_invoice_xml
from app.invoice_parser import InvoiceData, LineItem, Party


def test_build_ocr_xml_with_error() -> None:
    xml = build_ocr_xml(filename="doc.png", status="error", text="", error="missing tesseract")

    assert "<filename>doc.png</filename>" in xml
    assert "<status>error</status>" in xml
    assert "<error>missing tesseract</error>" in xml


def test_build_invoice_xml_upl_format() -> None:
    vendor = Party(name="ACME Sp. z o.o.", nip="1234567890", address_line1="ul. Przykładowa 1")
    buyer = Party(name="XYZ S.A.", nip="0987654321", address_line1="ul. Nabywcy 5")
    
    invoice = InvoiceData(
        invoice_number="FV/2024/01/001",
        issue_date="2024-01-15",
        sale_date="2024-01-15",
        vendor=vendor,
        buyer=buyer,
        total_net="1000.00",
        total_vat="230.00",
        total_gross="1230.00",
    )
    invoice.line_items = [
        LineItem(description="Service A", quantity="1", unit_price="1000.00", total="1000.00", vat_rate="23"),
    ]

    xml = build_invoice_xml(filename="invoice.jpg", status="ok", invoice=invoice)

    assert 'xmlns="http://crd.gov.pl/wzor/2023/06/29/12648/"' in xml
    assert "<P_2>FV/2024/01/001</P_2>" in xml
    assert "<P_1>2024-01-15</P_1>" in xml
    assert "<NIP>1234567890</NIP>" in xml
    assert "<Nazwa>ACME Sp. z o.o.</Nazwa>" in xml
    assert "<P_15>1230.00</P_15>" in xml
    assert "<P_7>Service A</P_7>" in xml
