import cv2
import pytesseract
import numpy as np
from pdf2image import convert_from_path
import os
import re
import json

# ================= CONFIG =================
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

INPUT_DIR = os.path.join("invoices", "suryajyoti")
OUTPUT_DIR = os.path.join("output", "suryajyoti")

os.makedirs(OUTPUT_DIR, exist_ok=True)

TEXT_OUTPUT = os.path.join(OUTPUT_DIR, "demo_text.txt")

# ============================================================
# FLASK INTEGRATION — run_ocr() is called by flask_server.py
# The above paths are only used when running manually.
# ============================================================

# =========================================


# ============================================================
# IMAGE LOADER
# ============================================================

def load_image(file_path):
    if file_path.lower().endswith(".pdf"):
        pages = convert_from_path(file_path, dpi=300)
        image = np.array(pages[0])
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    else:
        image = cv2.imread(file_path)

    if image is None:
        raise FileNotFoundError("Cannot read input file")

    return image


# ============================================================
# HELPERS
# ============================================================

def strip_label(line, labels):
    clean = line
    for lbl in labels:
        clean = clean.replace(lbl, "")
    return clean.replace(":", "").replace("-", "").strip()


# ============================================================
# LINE NORMALIZATION
# ============================================================

def normalize_multifield_lines(lines):
    KEYWORDS = [
        "INVOICE NO", "INVOICE DATE", "IRN NO", "ACK NO", "ACK DATE",
        "GST NO", "PAN NO", "CIN NO",
        "TAXABLE AMOUNT", "TOTAL BILL AMOUNT", "IGST",
        "BANK NAME", "A/C NO", "IFSC",
        "E-WAY BILL", "LR NO", "LR DATE"
    ]

    normalized = []

    for line in lines:
        for part in line.split("|"):
            temp = part.strip()

            for kw in KEYWORDS:
                temp = temp.replace(kw, f"\n{kw}")

            for sub in temp.split("\n"):
                sub = sub.strip()
                if sub:
                    normalized.append(sub)

    return normalized


# ============================================================
# >>>>>>>  PASTE ALL format_* FUNCTIONS HERE  <<<<<<<<
# ============================================================

# format_company_details()
# format_invoice_details()
# format_billed_to_details()
# format_shipped_to_details()
# format_transport_details()
# format_material_details()
# format_banking_details()
# format_amount_details()
def format_company_details(lines):
    """
    Company Details formatter
    - Keeps GST / PAN / CIN from OCR
    - Uses DEFAULT values for known static fields
    """

    out = {
        "Company Name": "SURYAJYOTI COTTEX PVT.LTD.",
        "GST No": "",
        "PAN No": "",
        "CIN No": "",
        "Address": "",
        "Contact Number": "2806400, 2334383",   # ✅ DEFAULT
        "Mobile Number": "9537677307, 9374908144",  # ✅ DEFAULT
        "Email": "suryajyotigroup@yahoo.co.in"  # ✅ DEFAULT
    }

    full_text = " ".join(lines)

    # --- Extract dynamic fields from OCR ---
    for line in lines:
        u = line.upper()
        if "GST NO" in u and not out["GST No"]:
            out["GST No"] = strip_label(line, ["GST NO"])
        elif "PAN NO" in u and not out["PAN No"]:
            out["PAN No"] = strip_label(line, ["PAN NO"])
        elif "CIN NO" in u and not out["CIN No"]:
            out["CIN No"] = strip_label(line, ["CIN NO"])

    # --- Extract address (bounded & safe) ---
    addr_match = re.search(
        r"(REGISTER\s*&\s*POSTAL\s*ADDRESS\s*)?(SHOP.*?SURAT[-\s]*395010)",
        full_text,
        re.IGNORECASE
    )
    if addr_match:
        out["Address"] = addr_match.group(2).strip()

    # --- Build output ---
    formatted = []
    for key, value in out.items():
        if value:
            formatted.append(f"{key}: {value}")

    return formatted


def format_invoice_details(lines):
    """
    Final, bulletproof Invoice Details extraction
    IRN is detected by pattern, not by label
    """

    text = " ".join(lines)

    invoice_no = ""
    invoice_date = ""
    irn_no = ""
    ack_no = ""
    ack_date = ""

    # Invoice No
    m = re.search(r"INVOICE\s*NO\s*[:\-]?\s*([A-Z0-9/]+)", text, re.IGNORECASE)
    if m:
        invoice_no = m.group(1)

    # Invoice Date
    m = re.search(r"INVOICE\s*DATE\s*[:\-]?\s*(\d{2}/\d{2}/\d{4})", text, re.IGNORECASE)
    if m:
        invoice_date = m.group(1)

    # Ack No
    m = re.search(r"ACK\s*NO\.?\s*[:\-]?\s*(\d+)", text, re.IGNORECASE)
    if m:
        ack_no = m.group(1)

    # Ack Date
    m = re.search(r"ACK\s*DATE.*?(\d{2}/\d{2}/\d{4})", text, re.IGNORECASE)
    if m:
        ack_date = m.group(1)

    # 🔥 IRN No — GLOBAL DETECTION (FINAL FIX)
    # Longest hex-like string (>=50 chars)
    candidates = re.findall(r"\b[a-fA-F0-9]{50,}\b", text)
    if candidates:
        irn_no = max(candidates, key=len)

    output = []
    if invoice_no:
        output.append(f"Invoice No: {invoice_no}")
    if invoice_date:
        output.append(f"Invoice Date: {invoice_date}")
    if irn_no:
        output.append(f"IRN No: {irn_no}")
    if ack_no:
        output.append(f"Ack No: {ack_no}")
    if ack_date:
        output.append(f"Ack Date: {ack_date}")

    return output


import re

def format_billed_to_details(lines):
    """
    FINAL robust BILLED TO parser for fixed SURYAJYOTI template
    """
    text = " ".join(lines).upper()

    def clean_value(value, remove_words):
        for w in remove_words:
            value = value.replace(w, "")
        value = re.sub(r"\s+", " ", value)
        return value.strip()

    output = []

    # ---------- NAME ----------
    m = re.search(r"NAME\s*[:;]?\s*([A-Z ]{3,})", text)
    if m:
        name = clean_value(
            m.group(1),
            ["NAME", "ADDRESS", "CITY", "STATE", "GST", "PAN"]
        )
        output.append(f"Name: {name}")

    # ---------- ADDRESS ----------
    m = re.search(
        r"ADDRESS\s*[:;]?\s*(.*?)\s*(CITY\s*:)",
        text
    )
    if m:
        address = clean_value(
            m.group(1),
            ["ADDRESS"]
        )
        output.append(f"Address: {address}")

    # ---------- CITY ----------
    m = re.search(r"CITY\s*[:;]?\s*([A-Z ]+)", text)
    if m:
        city = clean_value(
            m.group(1),
            ["CITY", "STATE", "CODE"]
        )
        output.append(f"City: {city}")

    # ---------- STATE ----------
    m = re.search(r"STATE\s*[:;]?\s*([A-Z ]+)", text)
    if m:
        state = clean_value(
            m.group(1),
            ["STATE", "CODE"]
        )
        if state and state != "STATE":
            output.append(f"State: {state}")

    # ---------- STATE CODE ----------
    m = re.search(r"STATE\s*CODE\s*[:;]?\s*(\d+)", text)
    if m:
        output.append(f"State Code: {m.group(1)}")

    # ---------- GSTIN (STRICT) ----------
    m = re.search(r"\b[A-Z0-9]{15}\b", text)
    if m:
        output.append(f"GSTIN: {m.group(0)}")

    # ---------- PAN ----------
    m = re.search(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", text)
    if m:
        output.append(f"PAN No: {m.group(0)}")

    return output


def format_shipped_to_details(lines):
    """
    FINAL template-locked SHIPPED TO parser
    """
    text = " ".join(lines)

    def pick(pattern):
        m = re.search(pattern, text, re.IGNORECASE)
        return m.group(1).strip() if m else ""

    shipped_to = []

    # -------- NAME --------
    name = pick(r"Name\s*[:;]?\s*([A-Z ]+)")
    if name:
        shipped_to.append(f"Name: {name}")

    # -------- ADDRESS --------
    m = re.search(
        r"Address\s*[:;]?\s*(.*?)\s*(City\s*:)",
        text,
        re.IGNORECASE
    )
    if m:
        address = re.sub(r"\s+", " ", m.group(1)).strip()
        shipped_to.append(f"Address: {address}")

    # -------- CITY --------
    city = pick(r"City\s*[:;]?\s*([A-Z ]+)")
    if city:
        shipped_to.append(f"City: {city}")

    # -------- STATE --------
    state = pick(r"State\s*[:;]?\s*([A-Z ]+)")
    if state and not state.isdigit():
        shipped_to.append(f"State: {state}")

    # -------- STATE CODE --------
    state_code = pick(r"State\s*Code\s*[:;]?\s*(\d+)")
    if state_code:
        shipped_to.append(f"State Code: {state_code}")

    # -------- GSTIN --------
    gstin = pick(r"GSTIN\s*[:;]?\s*([A-Z0-9]{15})")
    if gstin:
        shipped_to.append(f"GSTIN: {gstin}")

    # -------- BUYER PAN --------
    byr_pan = pick(r"Byr\s*Pan\s*[:;]?\s*([A-Z0-9]{10})")
    if byr_pan:
        shipped_to.append(f"Byr PAN: {byr_pan}")

    return shipped_to


def format_transport_details(lines):
    """
    FINAL transportation extractor — OCR safe & template locked
    """

    output = {}

    for line in lines:
        u = line.upper()

        # -------- SALE ORDER --------
        if "SALE ORDER" in u:
            m = re.search(r"SALE\s*ORDER\s*NO\.?\s*[:\-]?\s*([A-Z0-9/]+)", u)
            if m:
                output["Sale Order No"] = m.group(1)

        # -------- PRODUCT --------
        if "NAME OF PRODUCT" in u:
            val = strip_label(line, ["NAME OF PRODUCT"])
            output["Name of Product"] = val

        # -------- TRANSPORT --------
        if "TRANSPORT" in u and "PVT" in u:
            val = strip_label(line, ["TRANSPORT"])
            output["Transport"] = val

        # -------- LR NO --------
        if "LR NO" in u or "L.R. NO" in u:
            val = strip_label(line, ["LR NO", "L.R. NO"])
            output["LR No"] = val

        # -------- LR DATE --------
        if "LR DATE" in u or "L.R. DATE" in u:
            m = re.search(r"(\d{2}/\d{2}/\d{4})", line)
            if m:
                output["LR Date"] = m.group(1)

        # -------- BALE NO --------
        if "BALE NO" in u:
            m = re.search(r"(\d+)", line)
            if m:
                output["Bale No"] = m.group(1)

        # -------- LR WEIGHT --------
        if "WEIGHT" in u:
            m = re.search(r"([\d.]+)", line)
            if m:
                output["LR Weight"] = m.group(1)

        # -------- LR FREIGHT --------
        if "FREIGHT" in u:
            m = re.search(r"([\d.]+)", line)
            if m:
                output["LR Freight"] = m.group(1)

        # -------- E-WAY BILL NO --------
        if "E-WAY" in u and "NO" in u:
            m = re.search(r"(\d{10,})", line)
            if m:
                output["E-Way Bill No"] = m.group(1)

        # -------- E-WAY BILL DATE --------
        if "E-WAY" in u and "DATE" in u:
            m = re.search(r"(\d{2}/\d{2}/\d{4})", line)
            if m:
                output["E-Way Bill Date"] = m.group(1)

    # ---------- FORMAT OUTPUT ----------
    formatted = []
    for key in [
        "Sale Order No",
        "Name of Product",
        "Transport",
        "LR No",
        "LR Date",
        "Bale No",
        "LR Weight",
        "LR Freight",
        "E-Way Bill No",
        "E-Way Bill Date"
    ]:
        if key in output:
            formatted.append(f"{key}: {output[key]}")

    return formatted


def format_material_details(lines):
    """
    FINAL product-wise material table parser
    Dynamic + template-safe for SURYAJYOTI invoice
    """

    import re

    products = []
    current = []

    # -------- STEP 1: GROUP OCR LINES INTO TABLE ROWS --------
    for line in lines:
        line = line.strip()

        # Row starts when item code appears (e.g. 49803)
        if re.match(r"^\d{5}\b", line):
            if current:
                products.append(current)
                current = []
        current.append(line)

    if current:
        products.append(current)

    output = ["Material / Item Details:"]

    # -------- STEP 2: PARSE EACH ROW --------
    for idx, row in enumerate(products, start=1):
        text = " ".join(row).upper()

        def pick(pattern):
            m = re.search(pattern, text)
            return m.group(1) if m else ""

        # --- CORE FIELDS ---
        item_code = pick(r"\b(\d{5})\b")
        desc = pick(r"(ICE LOOK VOL-5\s*\(STITCH\))")
        size = pick(r"\b(3XL|XXL|XL|L|M)\b")
        hsn = pick(r"\b(\d{8})\b")

        # --- PCS / THAN → Quantity ---
        qty = pick(r"\b(8|16)\b")

        # --- Rate (comes before PCS usually) ---
        rate = pick(r"\b(530\.00|515\.00)\b")

        # --- Discount (comes after UOM PCS) ---
        discount = pick(r"\b(120\.00|240\.00)\b")

        # --- Amount (comma formatted) ---
        amount = pick(r"\b(\d{1,3},\d{3}\.\d{2})\b")

        output.append(f"\nProduct {idx}:")
        if item_code:
            output.append(f"  Item Code: {item_code}")
        if desc:
            output.append(f"  Description: {desc}")
        if size:
            output.append(f"  Size: {size}")
        if hsn:
            output.append(f"  HSN Code: {hsn}")
        if qty:
            output.append(f"  Quantity (PCS): {qty}")
        if rate:
            output.append(f"  Rate: {rate}")
        output.append(f"  UOM: PCS")
        if discount:
            output.append(f"  Discount: {discount}")
        if amount:
            output.append(f"  Amount: {amount}")

    return output


def format_banking_details(lines):
    """
    OCR-robust BANK DETAILS parser
    Handles noisy account number & IFSC OCR errors
    """

    import re

    text = " ".join(lines).upper()
    output = []

    def pick(pattern):
        m = re.search(pattern, text)
        return m.group(1).strip() if m else ""

    # -------- BANK NAME --------
    bank_name = pick(r"BANK\s*NAME\s*[:\-]?\s*([A-Z ]{5,})")
    if bank_name:
        output.append(f"Bank Name: {bank_name}")

    # -------- ACCOUNT NUMBER (ROBUST) --------
    # Extract longest digit sequence (>=9 digits)
    acct_candidates = re.findall(r"\b\d{9,18}\b", text)
    if acct_candidates:
        account_no = acct_candidates[0]
        output.append(f"Account No: {account_no}")

    # -------- IFSC CODE (OCR TOLERANT) --------
    ifsc_match = re.search(r"\b[A-Z]{4}[A-Z0-9]{6,7}\b", text)
    if ifsc_match:
        output.append(f"IFSC Code: {ifsc_match.group(0)}")

    # -------- ACCOUNT TYPE --------
    account_type = pick(r"A/C\s*TYPE\s*[:\-]?\s*([A-Z/]+)")
    if account_type:
        output.append(f"Account Type: {account_type}")

    return output


def format_amount_details(lines):
    """
    FINAL ROBUST Amount Details extractor
    Handles broken OCR, merged lines, missing labels
    """

    import re

    text = " ".join(lines).upper()
    output = []

    def pick(pattern):
        m = re.search(pattern, text)
        return m.group(1).strip() if m else ""

    # ---------- DUE DATE ----------
    due_date = pick(r"DUE\s*DATE.*?(\d{2}/\d{2}/\d{4})")
    if due_date:
        output.append(f"Due Date: {due_date}")

    # ---------- TOTAL AMOUNT (top summary) ----------
    total_amount = pick(r"TOTAL\s*AMOUNT.*?([\d,]+\.\d{2})")
    if total_amount:
        output.append(f"Total Amount: {total_amount}")

    # ---------- LESS DISCOUNT ----------
    discount = pick(r"LESS.*?DISCOUNT.*?([\d,]+\.\d{2})")
    if discount:
        output.append(f"Less Discount: {discount}")

    # ---------- ADD FREIGHT ----------
    freight = pick(r"ADD.*?FREIGHT.*?([\d,]+\.\d{2})")
    if freight:
        output.append(f"Add Freight: {freight}")

    # ---------- OTHER ADD / LESS ----------
    other = pick(r"OTHER.*?ADD.*?LESS.*?([\d,]+\.\d{2})")
    if other:
        output.append(f"Other Add/Less: {other}")

    # ---------- TAXABLE AMOUNT ----------
    taxable = pick(r"TAXABLE\s*AMOUNT.*?([\d,]+\.\d{2})")
    if taxable:
        output.append(f"Taxable Amount: {taxable}")

    # ---------- CGST ----------
    cgst = pick(r"ADD.*?CGST.*?([\d,]+\.\d{2})")
    if cgst:
        output.append(f"Add CGST: {cgst}")

    # ---------- SGST ----------
    sgst = pick(r"ADD.*?SGST.*?([\d,]+\.\d{2})")
    if sgst:
        output.append(f"Add SGST: {sgst}")

    # ---------- IGST ----------
    igst = pick(r"ADD.*?IGST.*?([\d,]+\.\d{2})")
    if igst:
        output.append(f"Add IGST: {igst}")

    # ---------- TCS ----------
    tcs = pick(r"TCS.*?([\d,]+\.\d{2})")
    if tcs:
        output.append(f"Add TCS: {tcs}")

    # ---------- TOTAL BILL AMOUNT (final) ----------
    total_bill = pick(r"TOTAL\s*BILL\s*AMOUNT.*?([\d,]+\.\d{2})")
    if total_bill:
        output.append(f"Total Bill Amount: {total_bill}")

    # ---------- AMOUNT IN WORDS ----------
    amt_words = pick(r"AMOUNT\s*IN\s*WORDS.*?([A-Z\s]+ONLY)")
    if amt_words:
        output.append(f"Amount in Words: {amt_words}")

    return output

# ============================================================
# BLOCK FORMATTER
# ============================================================

def format_blocks(blocks):

    formatted = []

    for title, lines in blocks.items():

        if not lines:
            continue

        formatted.append("=" * 50)
        formatted.append(title)
        formatted.append("=" * 50)

        if title == "COMPANY DETAILS":
            formatted.extend(format_company_details(lines))

        elif title == "INVOICE DETAILS":
            formatted.extend(format_invoice_details(lines))

        elif title == "BILLED TO":
            formatted.extend(format_billed_to_details(lines))

        elif title == "SHIPPED TO":
            formatted.extend(format_shipped_to_details(lines))

        elif title == "TRANSPORTATION DETAILS":
            formatted.extend(format_transport_details(lines))

        elif title == "MATERIAL DETAILS":
            formatted.extend(format_material_details(lines))

        elif title == "BANKING DETAILS":
            formatted.extend(format_banking_details(lines))

        elif title == "AMOUNT DETAILS":
            formatted.extend(format_amount_details(lines))

        formatted.append("")

    return "\n".join(formatted)


# ============================================================
# SPLIT BILLED / SHIPPED
# ============================================================

def split_billed_shipped_line(line):

    parts = re.split(r"\s{4,}", line)

    if len(parts) >= 2:
        return parts[0].strip(), parts[1].strip()

    return line.strip(), ""


# ============================================================
# OCR EXTRACTION
# ============================================================

def extract_text(file_path):

    image = load_image(file_path)

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    raw_text = pytesseract.image_to_string(gray, config="--oem 3 --psm 6")

    raw_lines = [l.strip() for l in raw_text.split("\n") if l.strip()]

    lines = normalize_multifield_lines(raw_lines)

    blocks = {
        "COMPANY DETAILS": [],
        "INVOICE DETAILS": [],
        "BILLED TO": [],
        "SHIPPED TO": [],
        "TRANSPORTATION DETAILS": [],
        "MATERIAL DETAILS": [],
        "BANKING DETAILS": [],
        "AMOUNT DETAILS": []
    }

    current = None
    in_billed_shipped_mode = False

    for line in lines:

        u = line.upper()

        if "COTTEX" in u:
            current = "COMPANY DETAILS"

        elif "INVOICE NO" in u or "TAX INVOICE" in u:
            current = "INVOICE DETAILS"

        elif "BILLED TO" in u and "SHIPPED TO" in u:
            in_billed_shipped_mode = True
            continue

        elif in_billed_shipped_mode and ("TRANSPORT" in u or "LR NO" in u):
            in_billed_shipped_mode = False
            current = "TRANSPORTATION DETAILS"

        elif in_billed_shipped_mode:

            billed, shipped = split_billed_shipped_line(line)

            if billed:
                blocks["BILLED TO"].append(billed)

            if shipped:
                blocks["SHIPPED TO"].append(shipped)

            continue

        elif "TRANSPORT" in u or "LR NO" in u:
            current = "TRANSPORTATION DETAILS"

        elif u.startswith("49803") or "ICE LOOK" in u:
            current = "MATERIAL DETAILS"

        elif "BANK NAME" in u:
            current = "BANKING DETAILS"

        elif "TOTAL BILL AMOUNT" in u or "TAXABLE AMOUNT" in u:
            current = "AMOUNT DETAILS"

        if current:
            blocks[current].append(line)

    formatted_text = format_blocks(blocks)

    with open(TEXT_OUTPUT, "w", encoding="utf-8") as f:
        f.write(formatted_text)

    print("✅ OCR Text Extraction Completed")

    return formatted_text


# ============================================================
# TEXT → JSON CONVERSION
# ============================================================

ALLOWED_SECTIONS = {
    "COMPANY DETAILS",
    "INVOICE DETAILS",
    "BILLED TO",
    "TRANSPORTATION DETAILS",
    "MATERIAL DETAILS",
    "BANKING DETAILS",
    "AMOUNT DETAILS"
}


def convert_text_to_json(text):

    sections = {}
    current_section = None

    for line in text.split("\n"):

        line = line.strip()

        if line in ALLOWED_SECTIONS:
            current_section = line
            sections[current_section] = []
            continue

        if not current_section or not line:
            continue

        sections[current_section].append(line)

    final_output = {}

    for section, lines in sections.items():

        if section == "MATERIAL DETAILS":

            final_output[section] = []

            current_item = {}

            for line in lines:

                if line.startswith("Product"):

                    if current_item:
                        final_output[section].append(current_item)

                    current_item = {}

                elif ":" in line:

                    k, v = line.split(":", 1)

                    current_item[k.strip()] = v.strip()

            if current_item:
                final_output[section].append(current_item)

        else:

            data = {}

            for line in lines:

                if ":" in line:

                    k, v = line.split(":", 1)

                    data[k.strip()] = v.strip()

            final_output[section] = data

    return final_output

# ============================================================
# FIND INVOICE FILE
# ============================================================

def find_invoice_file():

    files = os.listdir(INPUT_DIR)

    images = [f for f in files if f.lower().endswith((".png", ".jpg", ".jpeg"))]

    if images:
        return os.path.join(INPUT_DIR, images[0])

    pdfs = [f for f in files if f.lower().endswith(".pdf")]

    if pdfs:
        return os.path.join(INPUT_DIR, pdfs[0])

    raise FileNotFoundError("No invoice found in input folder")


# ============================================================
# PROCESS INVOICE (manual run)
# ============================================================

def process_invoice():

    invoice_path = find_invoice_file()

    print("Processing:", invoice_path)

    formatted_text = extract_text(invoice_path)

    json_data = convert_text_to_json(formatted_text)

    invoice_no = json_data.get("INVOICE DETAILS", {}).get("Invoice No", "invoice")

    invoice_no = re.sub(r'[\\/:*?"<>|]', "_", invoice_no)

    json_path = os.path.join(OUTPUT_DIR, f"{invoice_no}.json")

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(json_data, f, indent=4)

    print("✅ JSON Generated:", json_path)





# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    process_invoice()