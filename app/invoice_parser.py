from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal
from datetime import datetime


_POLISH_MONTHS = {
    "stycznia": 1,
    "lutego": 2,
    "marca": 3,
    "kwietnia": 4,
    "maja": 5,
    "czerwca": 6,
    "lipca": 7,
    "sierpnia": 8,
    "września": 9,
    "października": 10,
    "listopada": 11,
    "grudnia": 12,
}


def _normalize_date_str(s: str) -> str | None:
    s = s.strip()
    # YYYY-MM-DD or YYYY.MM.DD or YYYY/MM/DD
    m = re.match(r"^(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})$", s)
    if m:
        y, mo, d = m.group(1), m.group(2), m.group(3)
        return f"{int(y):04d}-{int(mo):02d}-{int(d):02d}"
    # DD.MM.YYYY or DD-MM-YYYY or DD/MM/YYYY
    m = re.match(r"^(\d{1,2})[.\-/](\d{1,2})[.\-/](\d{4})$", s)
    if m:
        d, mo, y = m.group(1), m.group(2), m.group(3)
        return f"{int(y):04d}-{int(mo):02d}-{int(d):02d}"
    # Polish textual month like '7 maja 2025' or '7 Maj 2025'
    m = re.match(r"^(\d{1,2})\s+([A-Za-ząćęłńóśżźĄĆĘŁŃÓŚŻŹ]+)\s+(\d{4})$", s, re.IGNORECASE)
    if m:
        d = int(m.group(1))
        mon = m.group(2).lower()
        y = int(m.group(3))
        mon_num = _POLISH_MONTHS.get(mon)
        if mon_num:
            return f"{y:04d}-{mon_num:02d}-{d:02d}"
    return None


@dataclass(slots=True)
class LineItem:
    description: str
    quantity: str | None = None
    unit: str = "szt."
    unit_price: str | None = None
    total: str | None = None
    vat_rate: str = "23"


@dataclass(slots=True)
class Party:
    name: str | None = None
    nip: str | None = None
    address_line1: str | None = None
    address_line2: str | None = None
    country: str = "PL"


@dataclass(slots=True)
class InvoiceData:
    invoice_number: str | None = None
    issue_date: str | None = None
    sale_date: str | None = None
    vendor: Party = field(default_factory=lambda: Party())
    buyer: Party = field(default_factory=lambda: Party())
    line_items: list[LineItem] = field(default_factory=list)
    total_net: str | None = None
    total_vat: str | None = None
    total_gross: str | None = None
    currency: str = "PLN"
    payment_term: str | None = None
    payment_method: str = "6"
    account_number: str | None = None
    raw_text: str = ""


def parse_invoice_text(text: str) -> InvoiceData:
    data = InvoiceData(raw_text=text)
    lines = text.split("\n")
    text_lower = text.lower()

    invoice_patterns = [
        r"(?:invoice|faktura|fv|nr?\.?\s*(?:faktury|rachunek))\D*([a-z0-9/\-]{3,20})",
        r"(?:fv|fa)\s*(?:[:\/\-])\s*(\d{4})[\/\-](\d{1,2})[\/\-](\d{3,4})",
    ]
    for pattern in invoice_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            if len(match.groups()) == 3:
                data.invoice_number = f"FV/{match.group(1)}/{match.group(2):02d}/{match.group(3):03d}"
            else:
                data.invoice_number = match.group(1)
            break

    # First try labeled date fields (issue/sale)
    # Accept both DD.MM.YYYY and YYYY-MM-DD labeled variants
    issue_patterns = [
        r"data wystawienia[:\s]*(\d{1,4}[.\-/]\d{1,2}[.\-/]\d{1,4})",
        r"data[:\s]*(\d{1,4}[.\-/]\d{1,2}[.\-/]\d{1,4})",
        r"date of issue[:\s]*(\d{1,4}[.\-/]\d{1,2}[.\-/]\d{1,4})",
    ]
    sale_patterns = [
        r"data sprzeda.?y[:\s]*(\d{1,4}[.\-/]\d{1,2}[.\-/]\d{1,4})",
        r"data sprzedazy[:\s]*(\d{1,4}[.\-/]\d{1,2}[.\-/]\d{1,4})",
        r"sale date[:\s]*(\d{1,4}[.\-/]\d{1,2}[.\-/]\d{1,4})",
    ]

    for pat in issue_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            norm = _normalize_date_str(m.group(1))
            if norm:
                data.issue_date = norm
                break

    for pat in sale_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            norm = _normalize_date_str(m.group(1))
            if norm:
                data.sale_date = norm
                break

    # If still missing issue_date, try any common date formats in the text (but don't copy to sale_date)
    if not data.issue_date:
        general_date = re.search(r"(\d{1,2}[.\-/]\d{1,2}[.\-/]\d{2,4})", text)
        if general_date:
            norm = _normalize_date_str(general_date.group(1))
            if norm:
                data.issue_date = norm

    nip_pattern = r"nip[:\s]*([0-9]{10})"
    nip_matches = re.findall(nip_pattern, text, re.IGNORECASE)
    if len(nip_matches) >= 1:
        data.vendor.nip = nip_matches[0]
    if len(nip_matches) >= 2:
        data.buyer.nip = nip_matches[1]

    vendor_keywords = ["sprzedawca", "dostawca", "vendor", "seller"]
    lines_upper = [line.upper() for line in lines]
    vendor_idx = next((i for i, line in enumerate(lines_upper) if any(kw in line.upper() for kw in vendor_keywords)), 0)

    if vendor_idx < len(lines):
        for i in range(vendor_idx, min(vendor_idx + 5, len(lines))):
            line_clean = lines[i].strip()
            if line_clean and "sp. z o.o" in line_clean.lower() or "sp. z o.o." in line_clean.lower() or "s.a." in line_clean.lower():
                data.vendor.name = line_clean
                break

    buyer_keywords = ["nabywca", "klient", "buyer", "customer"]
    buyer_idx = next((i for i, line in enumerate(lines_upper) if any(kw in line.upper() for kw in buyer_keywords)), -1)
    if buyer_idx > 0:
        for i in range(buyer_idx, min(buyer_idx + 5, len(lines))):
            line_clean = lines[i].strip()
            if line_clean and any(suffix in line_clean.lower() for suffix in ["sp. z o.o.", "s.a.", "s.c.", "ltd", "gmbh"]):
                data.buyer.name = line_clean
                break

    total_patterns = [
        r"(?:razem|suma|total|kwota do zapłaty|brutto)[:\s]*([0-9]+(?:[.,][0-9]{2})?)",
        r"(?:^|\s)([0-9]+(?:[.,][0-9]{2})?)\s*(?:pln|zł|eur|usd)(?:\s|$)",
    ]
    for pattern in total_patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if match:
            data.total_gross = match.group(1)
            break

    vat_pattern = r"(?:vat|podatek|tax)[:\s]*([0-9]+(?:[.,][0-9]{2})?)"
    vat_match = re.search(vat_pattern, text, re.IGNORECASE)
    if vat_match:
        data.total_vat = vat_match.group(1)

    if data.total_gross and data.total_vat:
        try:
            gross = float(data.total_gross.replace(",", "."))
            vat = float(data.total_vat.replace(",", "."))
            net = gross - vat
            data.total_net = f"{net:.2f}"
        except ValueError:
            pass

    item_keywords = ["pozycja", "lp\.", "item", "description", "pozycje", "pozycji"]
    section_keywords = ["usługa", "towar"]
    in_items = False
    for line in lines:
        line_clean = line.strip()
        
        if any(kw in line_clean.lower() for kw in item_keywords) and not in_items:
            in_items = True
            continue
        
        if in_items and line_clean:
            if any(kw in line_clean.lower() for kw in ["razem", "suma", "total", "netto", "vat", "brutto"]):
                in_items = False
                break
            
            parts = re.split(r"\s{2,}|\t", line_clean)
            if len(parts) >= 1 and not any(x in parts[0].lower() for x in ["razem", "suma", "total"]):
                item = LineItem(description=parts[0])
                numeric_parts = []
                
                for part in parts[1:]:
                    if part.lower() in ["szt.", "szt", "pcs", "pcs.", "pieces", "godz.", "godz", "m", "m2", "kg"]:
                        item.unit = part
                    elif part[0].isdigit() or "." in part:
                        try:
                            numeric_parts.append(float(part))
                        except ValueError:
                            pass
                    elif part.replace(".", "").isdigit() and int(part.replace(".", "")) < 100:
                        item.vat_rate = part.rstrip("%")
                
                if len(numeric_parts) >= 1:
                    item.quantity = str(numeric_parts[0])
                if len(numeric_parts) >= 2:
                    item.unit_price = str(numeric_parts[1])
                if len(numeric_parts) >= 3:
                    item.total = str(numeric_parts[2])
                elif len(numeric_parts) == 2:
                    item.total = str(numeric_parts[1])
                
                if item.description and item.description not in [x.description for x in data.line_items]:
                    data.line_items.append(item)

    payment_term_pattern = r"(?:termin|deadline|due\s+date)[:\s]*(\d{4}[.-]\d{1,2}[.-]\d{1,2})"
    payment_match = re.search(payment_term_pattern, text, re.IGNORECASE)
    if payment_match:
        data.payment_term = payment_match.group(1)

    account_pattern = r"(?:rachunek|account|iban)[:\s]*([a-z]{2}[0-9\s]{24,34})"
    account_match = re.search(account_pattern, text, re.IGNORECASE)
    if account_match:
        data.account_number = account_match.group(1).replace(" ", "")

    return data
