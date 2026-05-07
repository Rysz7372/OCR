from __future__ import annotations

from xml.dom import minidom
from xml.etree import ElementTree as ET

from app.invoice_parser import InvoiceData


def _prettify_xml(xml_string: str) -> str:
    """Format XML string with proper indentation."""
    dom = minidom.parseString(xml_string)
    return dom.toprettyxml(indent="  ").strip()


def build_ocr_xml(*, filename: str, status: str, text: str, error: str | None = None) -> str:
    root = ET.Element("ocrResult")
    filename_element = ET.SubElement(root, "filename")
    filename_element.text = filename

    status_element = ET.SubElement(root, "status")
    status_element.text = status

    text_element = ET.SubElement(root, "text")
    text_element.text = text

    if error:
        error_element = ET.SubElement(root, "error")
        error_element.text = error

    xml_string = ET.tostring(root, encoding="utf-8", xml_declaration=True).decode("utf-8")
    return _prettify_xml(xml_string)


def build_invoice_xml(*, filename: str, status: str, invoice: InvoiceData, error: str | None = None) -> str:
    from datetime import datetime

    if error:
        root = ET.Element("invoiceResult")
        filename_element = ET.SubElement(root, "filename")
        filename_element.text = filename
        status_element = ET.SubElement(root, "status")
        status_element.text = status
        error_element = ET.SubElement(root, "error")
        error_element.text = error
        xml_string = ET.tostring(root, encoding="utf-8", xml_declaration=True).decode("utf-8")
        return _prettify_xml(xml_string)

    root = ET.Element("Faktura")
    root.set("xmlns", "http://crd.gov.pl/wzor/2023/06/29/12648/")
    root.set("xmlns:xsi", "http://www.w3.org/2001/XMLSchema-instance")

    root.append(ET.Comment(" 1. NAGŁÓWEK TECHNICZNY "))
    naglowek = ET.SubElement(root, "Naglowek")
    kod_formularza = ET.SubElement(naglowek, "KodFormularza")
    kod_formularza.set("kodSystemowy", "FA (2)")
    kod_formularza.set("wersjaSchemy", "1-0E")
    kod_formularza.text = "FA"

    wariant = ET.SubElement(naglowek, "WariantFormularza")
    wariant.text = "2"

    data_utworzenia = ET.SubElement(naglowek, "DataWytworzeniaFa")
    data_utworzenia.text = datetime.now().isoformat()

    system_info = ET.SubElement(naglowek, "SystemInfo")
    system_info.text = "OCRService v1.0"

    root.append(ET.Comment(" 2. SPRZEDAWCA (Podmiot1) "))
    podmiot1 = ET.SubElement(root, "Podmiot1")
    dane_id_1 = ET.SubElement(podmiot1, "DaneIdentyfikacyjne")
    nip_1 = ET.SubElement(dane_id_1, "NIP")
    nip_1.text = invoice.vendor.nip or ""
    if not invoice.vendor.nip:
        nip_1.set("detected", "false")
    nazwa_1 = ET.SubElement(dane_id_1, "Nazwa")
    nazwa_1.text = invoice.vendor.name or ""
    if not invoice.vendor.name:
        nazwa_1.set("detected", "false")

    adres_1 = ET.SubElement(podmiot1, "Adres")
    kod_kraju_1 = ET.SubElement(adres_1, "KodKraju")
    kod_kraju_1.text = invoice.vendor.country
    if invoice.vendor.address_line1:
        adres_l1_1 = ET.SubElement(adres_1, "AdresL1")
        adres_l1_1.text = invoice.vendor.address_line1
    if invoice.vendor.address_line2:
        adres_l2_1 = ET.SubElement(adres_1, "AdresL2")
        adres_l2_1.text = invoice.vendor.address_line2

    root.append(ET.Comment(" 3. NABYWCA (Podmiot2) "))
    podmiot2 = ET.SubElement(root, "Podmiot2")
    dane_id_2 = ET.SubElement(podmiot2, "DaneIdentyfikacyjne")
    nip_2 = ET.SubElement(dane_id_2, "NIP")
    nip_2.text = invoice.buyer.nip or ""
    if not invoice.buyer.nip:
        nip_2.set("detected", "false")
    nazwa_2 = ET.SubElement(dane_id_2, "Nazwa")
    nazwa_2.text = invoice.buyer.name or ""
    if not invoice.buyer.name:
        nazwa_2.set("detected", "false")

    adres_2 = ET.SubElement(podmiot2, "Adres")
    kod_kraju_2 = ET.SubElement(adres_2, "KodKraju")
    kod_kraju_2.text = invoice.buyer.country
    if invoice.buyer.address_line1:
        adres_l1_2 = ET.SubElement(adres_2, "AdresL1")
        adres_l1_2.text = invoice.buyer.address_line1
    if invoice.buyer.address_line2:
        adres_l2_2 = ET.SubElement(adres_2, "AdresL2")
        adres_l2_2.text = invoice.buyer.address_line2

    root.append(ET.Comment(" 4. TREŚĆ FAKTURY "))
    fa = ET.SubElement(root, "Fa")
    kod_waluty = ET.SubElement(fa, "KodWaluty")
    kod_waluty.text = invoice.currency

    fa.append(ET.Comment(" data wystawienia "))
    p_1 = ET.SubElement(fa, "P_1")
    # Do NOT invent issue date; only use what was detected by OCR
    p_1.text = invoice.issue_date or ""
    if not invoice.issue_date:
        p_1.set("detected", "false")

    fa.append(ET.Comment(" numer faktury "))
    p_2 = ET.SubElement(fa, "P_2")
    # Only include invoice number if extracted from image
    p_2.text = invoice.invoice_number or ""
    if not invoice.invoice_number:
        p_2.set("detected", "false")

    fa.append(ET.Comment(" data sprzedaży "))
    p_6 = ET.SubElement(fa, "P_6")
    # Do NOT invent sale date; only use what was detected by OCR
    p_6.text = invoice.sale_date or ""
    if not invoice.sale_date:
        p_6.set("detected", "false")

    fa.append(ET.Comment(" Pozycje faktury "))

    row_nr = 1
    for item in invoice.line_items:
        fa_wiersz = ET.SubElement(fa, "FaWiersz")

        nr_wiersza = ET.SubElement(fa_wiersz, "NrWierszaFa")
        nr_wiersza.text = str(row_nr)

        fa_wiersz.append(ET.Comment(" nazwa towaru/usługi "))
        p_7 = ET.SubElement(fa_wiersz, "P_7")
        p_7.text = item.description

        fa_wiersz.append(ET.Comment(" jednostka miary "))
        p_8a = ET.SubElement(fa_wiersz, "P_8A")
        p_8a.text = item.unit

        fa_wiersz.append(ET.Comment(" ilość "))
        p_8b = ET.SubElement(fa_wiersz, "P_8B")
        p_8b.text = item.quantity or "1"

        fa_wiersz.append(ET.Comment(" cena jednostkowa netto "))
        p_9a = ET.SubElement(fa_wiersz, "P_9A")
        p_9a.text = item.unit_price or "0.00"

        fa_wiersz.append(ET.Comment(" wartość netto "))
        p_11 = ET.SubElement(fa_wiersz, "P_11")
        p_11.text = item.total or "0.00"

        fa_wiersz.append(ET.Comment(" stawka VAT (%) "))
        p_12 = ET.SubElement(fa_wiersz, "P_12")
        p_12.text = item.vat_rate

        row_nr += 1

    fa.append(ET.Comment(" Podsumowanie VAT "))
    fa.append(ET.Comment(" suma netto dla stawki 23% "))
    p_13_1 = ET.SubElement(fa, "P_13_1")
    p_13_1.text = invoice.total_net or "0.00"

    fa.append(ET.Comment(" kwota VAT dla stawki 23% "))
    p_14_1 = ET.SubElement(fa, "P_14_1")
    p_14_1.text = invoice.total_vat or "0.00"

    fa.append(ET.Comment(" kwota należności ogółem (brutto) "))
    p_15 = ET.SubElement(fa, "P_15")
    p_15.text = invoice.total_gross or "0.00"

    if invoice.payment_term or invoice.account_number:
        fa.append(ET.Comment(" Płatność "))
        platnosc = ET.SubElement(fa, "Platnosc")
        if invoice.payment_term:
            termin_platnosci = ET.SubElement(platnosc, "TerminPlatnosci")
            termin = ET.SubElement(termin_platnosci, "Termin")
            termin.text = invoice.payment_term
        forma_platnosci = ET.SubElement(platnosc, "FormaPlatnosci")
        forma_platnosci.text = invoice.payment_method
        if invoice.account_number:
            nr_rachunku = ET.SubElement(platnosc, "NrRachunku")
            nr_rachunku.text = invoice.account_number

    xml_string = ET.tostring(root, encoding="utf-8", xml_declaration=True).decode("utf-8")
    return _prettify_xml(xml_string)
