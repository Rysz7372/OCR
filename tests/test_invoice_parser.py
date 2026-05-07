from app.invoice_parser import parse_invoice_text


def test_parse_invoice_with_basic_data() -> None:
    text = """
    FAKTURA FV/2024/01/001
    Data wystawienia: 2024-01-15
    NIP: 1234567890
    Sprzedawca: ACME Sp. z o.o.
    
    NIP: 0987654321
    Nabywca: XYZ S.A.
    
    Pozycje:
    Usługa A  10  szt.  100.00  1000.00  23
    Usługa B  5   szt.  200.00  1000.00  23
    
    Razem netto: 2000.00
    VAT: 460.00
    Razem brutto: 2460.00
    """
    result = parse_invoice_text(text)

    assert result.invoice_number
    assert result.issue_date
    assert result.vendor.nip == "1234567890"
    assert result.vendor.name
    assert result.buyer.nip == "0987654321"
    assert len(result.line_items) > 0
    assert result.total_gross


def test_parse_invoice_extracts_nip_and_names() -> None:
    text = """
    Sprzedawca: ABC Sp. z o.o.
    NIP: 1111111111
    
    Nabywca: XYZ S.A.
    NIP: 2222222222
    """
    result = parse_invoice_text(text)

    assert result.vendor.nip == "1111111111"
    assert result.buyer.nip == "2222222222"
