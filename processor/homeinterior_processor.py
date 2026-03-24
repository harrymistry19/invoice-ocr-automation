import os
import re
import json
import cv2
import pytesseract
import numpy as np
from pdf2image import convert_from_path

# -------------------------------------------------
# CONFIG
# -------------------------------------------------

BASE_DIR = os.getcwd()

INVOICE_DIR = os.path.join(BASE_DIR, "invoices", "homeinterior")
OUTPUT_DIR = os.path.join(BASE_DIR, "output", "homeinterior")

TEXT_OUTPUT_FILE = os.path.join(
    OUTPUT_DIR,
    "demo_text.txt"
)

IMAGE_EXTENSIONS = [".jpg", ".jpeg", ".png"]
PDF_EXTENSION = ".pdf"


# -------------------------------------------------
# IMAGE PREPROCESSING
# -------------------------------------------------

def preprocess_image(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.medianBlur(gray, 3)

    thresh = cv2.adaptiveThreshold(
        gray,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        2
    )
    return thresh


# -------------------------------------------------
# OCR CORE
# -------------------------------------------------

def perform_ocr(image):
    config = r"--oem 3 --psm 6 -c preserve_interword_spaces=1"
    return pytesseract.image_to_string(
        image,
        lang="eng",
        config=config
    )


def extract_from_image(image_path):
    print(f"[INFO] Using IMAGE: {os.path.basename(image_path)}")
    img = cv2.imread(image_path)
    processed = preprocess_image(img)
    return perform_ocr(processed)


def extract_from_pdf(pdf_path):
    print(f"[INFO] Using PDF: {os.path.basename(pdf_path)}")

    pages = convert_from_path(pdf_path, dpi=300)

    full_text = ""

    for i, page in enumerate(pages):
        print(f"[INFO] OCR page {i+1}")
        img = np.array(page)
        processed = preprocess_image(img)
        full_text += perform_ocr(processed) + "\n\n"

    return full_text


# -------------------------------------------------
# FORMAT FUNCTIONS
# (COPY EXACTLY FROM ORIGINAL EXTRACT FILE)
# -------------------------------------------------

# PASTE ALL format_* FUNCTIONS HERE
# format_company_details
# format_billing_details
# format_invoice_details
# format_transport_details
# format_material_details
# format_banking_details
# format_amount_details
# format_invoice_details_from_original

def format_company_details(ocr_text):
    """
    Formats company details and removes them from OCR text
    """

    # -------- STATIC COMPANY DATA --------
    company_name = "HOME INTERIOR"
    gstin = "24DKCPM2911K1ZA"
    pan = "DKCPM2911K"
    mobile = "9898608415"

    address_lines = [
        "PLOT NO: 320/321, AMBIKA IND-1",
        "OPP. JAINAM CERAMIC AND TILES",
        "GANDHI KUTIR, OLIVE CIRCLE",
        "BHATAR, SURAT"
    ]

    # -------- FORMAT SECTION --------
    formatted_section = []
    formatted_section.append("=" * 40)
    formatted_section.append("SECTION 1 : COMPANY DETAILS")
    formatted_section.append("=" * 40)
    formatted_section.append(f"Company Name : {company_name}")
    formatted_section.append(f"GSTIN        : {gstin}")
    formatted_section.append(f"PAN          : {pan}")
    formatted_section.append(f"Mobile No    : {mobile}")
    formatted_section.append("Address      :")

    for line in address_lines:
        formatted_section.append(line)

    formatted_section.append("")

    # -------- REMOVE FROM OCR TEXT --------
    skip_keywords = [
        "HOME INTERIOR",
        "PLOT NO",
        "AMBIKA IND",
        "JAINAM CERAMIC",
        "GANDHI KUTIR",
        "OLIVE CIRCLE",
        "GSTIN",
        "PAN",
        "Mob"
    ]

    remaining_lines = []
    for line in ocr_text.splitlines():
        if any(key in line.upper() for key in skip_keywords):
            continue
        remaining_lines.append(line)

    remaining_ocr_text = "\n".join(remaining_lines).strip()

    return "\n".join(formatted_section), remaining_ocr_text


def format_billing_details(ocr_text):
    """
    Formats Section 2 (Billing Details) in dictionary style
    """

    lines = ocr_text.splitlines()

    address_lines = []
    remaining_lines = []

    customer_name = None
    customer_gstin = None
    state_code = None
    state_name = None
    city = None

    capture = False

    # -------- CAPTURE NAME & ADDRESS --------
    for line in lines:
        upper_line = line.upper()

        if "BILLED TO" in upper_line:
            capture = True
            continue

        if capture and (
            "BROKER NAME" in upper_line
            or "TRANSPORT" in upper_line
            or "LR.NO" in upper_line
        ):
            capture = False

        if capture:
            left_part = line.split("|")[0].strip()

            if left_part.upper().startswith("STATE"):
                continue

            if left_part:
                if not customer_name:
                    customer_name = left_part
                else:
                    address_lines.append(left_part)
        else:
            remaining_lines.append(line)

    # -------- HARD-MAPPED GSTIN --------
    if customer_name and "GALAXYERP SOFTWARE PRIVATE LIMI" in customer_name.upper():
        customer_gstin = "24AALCG5076G1ZH"

    # -------- STATE & CODE EXTRACTION --------
    for line in lines:
        if "STATE" in line.upper() and "-" in line:
            left = line.split("|")[0]
            parts = left.split(":")[-1].strip().split("-")
            if len(parts) == 2:
                state_code = parts[0].strip()
                state_name = parts[1].strip()
            break

    # -------- CITY EXTRACTION --------
    # Take last meaningful address line as city
    if address_lines:
        city = address_lines[-1].strip().upper()

    # -------- FORMAT OUTPUT --------
    formatted = []
    formatted.append("=" * 40)
    formatted.append("SECTION 2 : BILLING DETAILS")
    formatted.append("=" * 40)

    if customer_name:
        formatted.append(f"Name    : {customer_name}")

    if address_lines:
        formatted.append(f"Address : {address_lines[0]}")
        for line in address_lines[1:]:
            formatted.append(f"          {line}")

    if city:
        formatted.append(f"City    : {city}")

    if customer_gstin:
        formatted.append(f"GSTIN   : {customer_gstin}")

    if state_name:
        formatted.append(f"State   : {state_name}")

    if state_code:
        formatted.append(f"Code    : {state_code}")

    formatted.append("")

    remaining_ocr_text = "\n".join(remaining_lines).strip()

    return "\n".join(formatted), remaining_ocr_text

def format_invoice_details(ocr_text):
    """
    Formats Section 3 (Invoice Details) using regex-based extraction
    """

    # -------- REGEX EXTRACTION (ROBUST) --------
    invoice_no = None
    invoice_date = None
    challan_no = None
    challan_date = None
    place_of_supply = None

    patterns = {
        "invoice_no": r"Invoice\s*No\s*[:\-]?\s*([A-Z0-9\/\-]+)",
        "invoice_date": r"Invoice\s*Date\s*[:\-]?\s*([0-9\-\/]+)",
        "challan_no": r"Challan\s*No\s*[:\-]?\s*([A-Z0-9\-]+)",
        "challan_date": r"Challan\s*Date\s*[:\-]?\s*([0-9\-\/]+|-\s*-)",
        "place_of_supply": r"Place\s*Of\s*Sup\.?\s*[:\-]?\s*([0-9]+\s*-\s*[A-Z]+)"
    }

    if m := re.search(patterns["invoice_no"], ocr_text, re.IGNORECASE):
        invoice_no = m.group(1)

    if m := re.search(patterns["invoice_date"], ocr_text, re.IGNORECASE):
        invoice_date = m.group(1)

    if m := re.search(patterns["challan_no"], ocr_text, re.IGNORECASE):
        challan_no = m.group(1)

    if m := re.search(patterns["challan_date"], ocr_text, re.IGNORECASE):
        challan_date = m.group(1)

    if m := re.search(patterns["place_of_supply"], ocr_text, re.IGNORECASE):
        place_of_supply = m.group(1).replace(" ", "")

    # -------- FORMAT OUTPUT --------
    formatted = []
    formatted.append("=" * 40)
    formatted.append("SECTION 3 : INVOICE DETAILS")
    formatted.append("=" * 40)

    if invoice_no:
        formatted.append(f"Invoice No    : {invoice_no}")

    if invoice_date:
        formatted.append(f"Invoice Date  : {invoice_date}")

    if challan_no:
        formatted.append(f"Challan No    : {challan_no}")

    if challan_date:
        formatted.append(f"Challan Date  : {challan_date}")

    if place_of_supply:
        formatted.append(f"Place Of Sup. : {place_of_supply}")

    formatted.append("")

    # -------- REMOVE INVOICE DETAIL LINES FROM OCR --------
    cleaned_text = ocr_text
    for pat in patterns.values():
        cleaned_text = re.sub(pat, "", cleaned_text, flags=re.IGNORECASE)

    cleaned_text = "\n".join(
        line for line in cleaned_text.splitlines()
        if line.strip()
    )

    return "\n".join(formatted), cleaned_text


def format_transport_details(ocr_text):
    """
    Formats Section 4 (Transport Details) correctly using regex
    """

    lines = ocr_text.splitlines()
    remaining_lines = []

    broker_name = ""
    transport = ""
    lr_no = ""
    date = ""
    to_city = ""

    for line in lines:
        clean = line.replace("|", " ").strip()
        upper = clean.upper()

        # ---------- LINE 1 : Broker Name & Transport ----------
        if "BROKER NAME" in upper and "TRANSPORT" in upper:
            # Broker Name
            m = re.search(r"Broker\s*Name\s*:\s*(.*?)\s*Transport", clean, re.IGNORECASE)
            if m:
                broker_name = m.group(1).strip()

            # Transport
            m = re.search(r"Transport\s*:\s*(.*)", clean, re.IGNORECASE)
            if m:
                transport = m.group(1).strip()

            continue

        # ---------- LINE 2 : LR No, Date, To City ----------
        if "LR.NO" in upper and "DATE" in upper and "TO CITY" in upper:
            # LR No (may be empty)
            m = re.search(r"LR\.?NO\.?\s*:\s*(.*?)\s*Date", clean, re.IGNORECASE)
            if m:
                lr_no = m.group(1).strip()

            # Date
            m = re.search(r"Date\s*:\s*([0-9\-]+)", clean, re.IGNORECASE)
            if m:
                date = m.group(1).strip()

            # To City
            m = re.search(r"To\s*City\s*:\s*([A-Z]+)", clean, re.IGNORECASE)
            if m:
                to_city = m.group(1).strip()

            continue

        remaining_lines.append(line)

    # ---------- FORMAT OUTPUT ----------
    formatted = []
    formatted.append("=" * 40)
    formatted.append("SECTION 4 : TRANSPORT DETAILS")
    formatted.append("=" * 40)
    formatted.append(f"Broker Name : {broker_name}")
    formatted.append(f"Transport   : {transport}")
    formatted.append(f"LR No       : {lr_no}")
    formatted.append(f"Date        : {date}")
    formatted.append(f"To City     : {to_city}")
    formatted.append("")

    remaining_ocr_text = "\n".join(remaining_lines).strip()

    return "\n".join(formatted), remaining_ocr_text


def format_material_details(ocr_text):
    """
    Formats Section 5 (Material Details + Totals)
    Extracts ALL items and summary row dynamically
    """

    import re

    lines = ocr_text.splitlines()
    remaining_lines = []

    items = []
    in_table = False

    total_qty = None
    total_taxable = None
    total_sgst = None
    total_cgst = None
    grand_total = None

    for line in lines:
        upper = line.upper()

        # ---------- TABLE START ----------
        if "NAME OF PRODUCT" in upper and "HSN" in upper:
            in_table = True
            continue

        # ---------- TOTAL ROW ----------
        if in_table and "TOTAL....." in upper:
            clean = line.replace("|", " ").replace("]", " ").replace(")", " ")
            nums = re.findall(r"\d+\.\d+|\d+", clean)

            if len(nums) >= 5:
                total_qty = nums[1]
                total_taxable = nums[-4]
                total_sgst = nums[-3]
                total_cgst = nums[-2]
                grand_total = nums[-1]

            in_table = False
            continue

        # ---------- ITEM ROW ----------
        if in_table:
            row_match = re.match(r"\|\s*([0-9A-Z])\s*\|(.*)", line)
            if not row_match:
                continue

            row = row_match.group(2)

            clean = row.replace("|", " ").replace("]", " ").replace(")", " ")
            clean = re.sub(r"\s+", " ", clean).strip()

            # 🔧 FIX: locate FIRST 3+ digit number as HSN
            hsn_match = re.search(r"\b\d{3,}\b", clean)
            if not hsn_match:
                continue

            hsn = hsn_match.group()
            name = clean[:hsn_match.start()].strip()
            rest = clean[hsn_match.end():].strip()

            numbers = re.findall(r"\d+\.\d+|\d+", rest)

            # Still require right-side stability
            if len(numbers) < 7:
                continue

            # Map from RIGHT (stable)
            total = numbers[-1]
            cgst = numbers[-2]
            sgst = numbers[-3]
            gst_rate = numbers[-4]
            taxable = numbers[-5]
            amount = numbers[-6]
            rate = numbers[-7]
            net_rate = numbers[-8] if len(numbers) >= 8 else ""
            pcs = numbers[-9] if len(numbers) >= 9 else ""

            item = {
                "name": name,
                "hsn": hsn,
                "pcs": pcs,
                "net_rate": net_rate,
                "rate": rate,
                "amount": amount,
                "taxable": taxable,
                "gst_rate": gst_rate,
                "sgst": sgst,
                "cgst": cgst,
                "total": total
            }

            items.append(item)
        else:
            remaining_lines.append(line)

    # ---------- FORMAT OUTPUT ----------
    formatted = []
    formatted.append("=" * 40)
    formatted.append("SECTION 5 : MATERIAL DETAILS")
    formatted.append("=" * 40)

    for idx, item in enumerate(items, start=1):
        formatted.append(f"Item {idx}")
        formatted.append(f"  Name           : {item['name']}")
        formatted.append(f"  HSN Code       : {item['hsn']}")
        formatted.append(f"  Pcs            : {item['pcs']}")
        formatted.append(f"  Net Rate       : {item['net_rate']}")
        formatted.append(f"  Rate           : {item['rate']}")
        formatted.append(f"  Amount         : {item['amount']}")
        formatted.append(f"  Taxable Value  : {item['taxable']}")
        formatted.append(f"  GST Rate       : {item['gst_rate']}")
        formatted.append(f"  SGST Amount    : {item['sgst']}")
        formatted.append(f"  CGST Amount    : {item['cgst']}")
        formatted.append(f"  Total          : {item['total']}")
        formatted.append("")

    # ---------- TOTAL SUMMARY ----------
    if grand_total:
        formatted.append("TOTAL SUMMARY")
        formatted.append(f"  Total Quantity      : {total_qty}")
        formatted.append(f"  Total Taxable Value : {total_taxable}")
        formatted.append(f"  Total SGST          : {total_sgst}")
        formatted.append(f"  Total CGST          : {total_cgst}")
        formatted.append(f"  Grand Total         : {grand_total}")
        formatted.append("")

    remaining_ocr_text = "\n".join(remaining_lines).strip()

    return "\n".join(formatted), remaining_ocr_text


def format_banking_details(ocr_text):
    """
    Formats Section 6 (Banking Details) dynamically
    """

    lines = ocr_text.splitlines()
    remaining_lines = []

    bank_name = None
    account_no = None
    ifsc = None
    msme_no = None

    for line in lines:
        clean = line.replace("|", " ").strip()
        upper = clean.upper()

        # Bank name & branch
        if "BANK" in upper and bank_name is None:
            bank_name = clean
            continue

        # Account number
        if "A/C" in upper or "A/C :" in upper:
            m = re.search(r"A/C\s*[:\-]?\s*([0-9]+)", clean, re.IGNORECASE)
            if m:
                account_no = m.group(1)

            # IFSC usually on same line
            m = re.search(r"IFSC\s*[:\-]?\s*([A-Z0-9]+)", clean, re.IGNORECASE)
            if m:
                ifsc = m.group(1)
            continue

        # MSME number
        if "MSME" in upper:
            m = re.search(r"MSME\s*NO\s*[:\-]?\s*([A-Z0-9\-]+)", clean, re.IGNORECASE)
            if m:
                msme_no = m.group(1)
            continue

        remaining_lines.append(line)

    # -------- FORMAT OUTPUT --------
    formatted = []
    formatted.append("=" * 40)
    formatted.append("SECTION 6 : BANKING DETAILS")
    formatted.append("=" * 40)

    if bank_name:
        formatted.append(f"Bank Name     : {bank_name}")

    if account_no:
        formatted.append(f"Account No    : {account_no}")

    if ifsc:
        formatted.append(f"IFSC Code     : {ifsc}")

    if msme_no:
        formatted.append(f"MSME No       : {msme_no}")

    formatted.append("")

    remaining_ocr_text = "\n".join(remaining_lines).strip()

    return "\n".join(formatted), remaining_ocr_text


def format_amount_details(ocr_text):
    """
    Formats Section 7 (Amount Summary) dynamically
    """

    tax_percent = None
    assessable_value = None
    cgst = None
    sgst = None
    igst = None
    cess = None
    total_tax = None

    payment_days = None
    due_date = None
    net_amount = None
    amount_words = None

    lines = ocr_text.splitlines()
    remaining_lines = []

    for line in lines:
        clean = line.replace("|", " ").strip()
        upper = clean.upper()

        # ---------- TAX TABLE ----------
        if re.match(r"^\d+(\.\d+)?\s+\d+(\.\d+)?", clean):
            nums = re.findall(r"\d+\.\d+|\d+", clean)
            if len(nums) >= 7:
                tax_percent = nums[0]
                assessable_value = nums[1]
                cgst = nums[2]
                sgst = nums[3]
                igst = nums[4]
                cess = nums[5]
                total_tax = nums[6]
            continue

        # ---------- PAYMENT LINE ----------
        if "PAYMENT WITHIN" in upper and "NET AMOUNT" in upper:
            m = re.search(r"PAYMENT\s+WITHIN\s+(\d+)\s+DAYS", upper)
            if m:
                payment_days = m.group(1)

            m = re.search(r"DUE\s+DATE\s*:\s*([0-9\-\/]+)", clean, re.IGNORECASE)
            if m:
                due_date = m.group(1)

            m = re.search(r"NET\s+AMOUNT\s+RS\.?\s*[:\-]?\s*([0-9\.]+)", clean, re.IGNORECASE)
            if m:
                net_amount = m.group(1)
            continue

        # ---------- AMOUNT IN WORDS ----------
        if "RS." in upper and "WORDS" in upper:
            m = re.search(r"WORDS\s*\)\s*:\s*(.*)", clean, re.IGNORECASE)
            if m:
                amount_words = m.group(1).strip()
            continue

        remaining_lines.append(line)

    # ---------- FORMAT OUTPUT ----------
    formatted = []
    formatted.append("=" * 40)
    formatted.append("SECTION 7 : AMOUNT SUMMARY")
    formatted.append("=" * 40)

    if tax_percent:
        formatted.append(f"Tax %              : {tax_percent}")

    if assessable_value:
        formatted.append(f"Assessable Value   : {assessable_value}")

    if cgst:
        formatted.append(f"CGST               : {cgst}")

    if sgst:
        formatted.append(f"SGST               : {sgst}")

    if igst:
        formatted.append(f"IGST               : {igst}")

    if cess:
        formatted.append(f"CESS               : {cess}")

    if total_tax:
        formatted.append(f"Total Tax          : {total_tax}")

    if payment_days:
        formatted.append(f"Payment Within     : {payment_days} Days")

    if due_date:
        formatted.append(f"Due Date           : {due_date}")

    if net_amount:
        formatted.append(f"Net Amount         : {net_amount}")

    if amount_words:
        formatted.append(f"Amount In Words    : {amount_words}")

    formatted.append("")

    remaining_ocr_text = "\n".join(remaining_lines).strip()

    return "\n".join(formatted), remaining_ocr_text


def format_invoice_details_from_original(ocr_text):
    """
    Extracts Section 3 (Invoice Details) from ORIGINAL OCR text
    Header metadata – independent of other sections
    """

    invoice_no = None
    invoice_date = None
    challan_no = None
    challan_date = None
    place_of_supply = None

    # Normalize OCR text once
    text = ocr_text.replace("|", " ")

    patterns = {
        "invoice_no": r"Invoice\s*No\s*[:\-]?\s*([A-Z0-9\/\-]+)",
        "invoice_date": r"Invoice\s*Date\s*[:\-]?\s*([0-9\-\/]+)",
        "challan_no": r"Challan\s*No\s*[:\-]?\s*([A-Z0-9\-]+)",
        "challan_date": r"Challan\s*Date\s*[:\-]?\s*([0-9\-\/]+|-)",
        "place_of_supply": r"Place\s*Of\s*Sup\.?\s*[:\-]?\s*([0-9]+\s*-\s*[A-Z]+)"
    }

    if m := re.search(patterns["invoice_no"], text, re.IGNORECASE):
        invoice_no = m.group(1)

    if m := re.search(patterns["invoice_date"], text, re.IGNORECASE):
        invoice_date = m.group(1)

    if m := re.search(patterns["challan_no"], text, re.IGNORECASE):
        challan_no = m.group(1)

    if m := re.search(patterns["challan_date"], text, re.IGNORECASE):
        challan_date = m.group(1)

    if m := re.search(patterns["place_of_supply"], text, re.IGNORECASE):
        place_of_supply = m.group(1).replace(" ", "")

    # -------- FORMAT OUTPUT --------
    formatted = []
    formatted.append("=" * 40)
    formatted.append("SECTION 3 : INVOICE DETAILS")
    formatted.append("=" * 40)

    if invoice_no:
        formatted.append(f"Invoice No    : {invoice_no}")

    if invoice_date:
        formatted.append(f"Invoice Date  : {invoice_date}")

    if challan_no:
        formatted.append(f"Challan No    : {challan_no}")

    if challan_date:
        formatted.append(f"Challan Date  : {challan_date}")

    if place_of_supply:
        formatted.append(f"Place Of Sup. : {place_of_supply}")

    formatted.append("")

    return "\n".join(formatted)
# -------------------------------------------------
# TEXT EXTRACTION PIPELINE
# -------------------------------------------------

def extract_text(invoice_path):

    ext = os.path.splitext(invoice_path)[1].lower()

    if ext in IMAGE_EXTENSIONS:
        ocr_text = extract_from_image(invoice_path)

    elif ext == PDF_EXTENSION:
        ocr_text = extract_from_pdf(invoice_path)

    else:
        raise Exception("Unsupported file type")

    print("✅ OCR completed")

    # -------- SECTION 1 --------
    formatted_output, remaining = format_company_details(ocr_text)

    # -------- SECTION 3 (HEADER) --------
    sec3 = format_invoice_details_from_original(ocr_text)
    formatted_output += "\n" + sec3

    # -------- SECTION 2 --------
    sec2, remaining = format_billing_details(remaining)
    formatted_output += "\n" + sec2

    # -------- SECTION 4 --------
    sec4, remaining = format_transport_details(remaining)
    formatted_output += "\n" + sec4

    # -------- SECTION 5 --------
    sec5, remaining = format_material_details(remaining)
    formatted_output += "\n" + sec5

    # -------- SECTION 6 --------
    sec6, remaining = format_banking_details(remaining)
    formatted_output += "\n" + sec6

    # -------- SECTION 7 --------
    sec7, remaining = format_amount_details(remaining)
    formatted_output += "\n" + sec7

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    with open(TEXT_OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(formatted_output)

    print(f"[TEXT OUTPUT] {TEXT_OUTPUT_FILE}")

    return TEXT_OUTPUT_FILE


# -------------------------------------------------
# TEXT TO JSON
# -------------------------------------------------

def convert_text_to_json(txt_file_path):

    with open(txt_file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    data = {}
    current_section = None
    current_items = []
    current_item = None

    for line in lines:
        line = line.rstrip()

        # -------- SECTION HEADER --------
        section_match = re.match(r"SECTION\s+\d+\s*:\s*(.+)", line)

        if section_match:

            if current_section:
                if current_items:
                    data[current_section]["items"] = current_items

                current_items = []
                current_item = None

            current_section = section_match.group(1).strip()
            data[current_section] = {}

            continue

        # -------- STOP ITEM PARSING AT TOTAL SUMMARY --------
        if current_item is not None and line.strip().upper() == "TOTAL SUMMARY":

            current_items.append(current_item)
            current_item = None

            continue

        # -------- ITEM BLOCK --------
        if re.match(r"Item\s+\d+", line):

            if current_item:
                current_items.append(current_item)

            current_item = {}
            continue

        if current_item is not None:

            kv = re.match(r"\s*(.+?)\s*:\s*(.+)", line)

            if kv:
                key = kv.group(1).strip().lower().replace(" ", "_")
                value = kv.group(2).strip()
                current_item[key] = value

            continue

        # -------- NORMAL KEY VALUE --------
        kv = re.match(r"\s*(.+?)\s*:\s*(.+)", line)

        if kv and current_section:

            key = kv.group(1).strip().lower().replace(" ", "_")
            value = kv.group(2).strip()

            data[current_section][key] = value

    if current_item:
        current_items.append(current_item)

    if current_section and current_items:
        data[current_section]["items"] = current_items

    return data


# -------------------------------------------------
# INVOICE FILE DETECTION
# (IMAGE PRIORITY OVER PDF)
# -------------------------------------------------

def get_invoice_file():

    if not os.path.exists(INVOICE_DIR):
        return None

    files = os.listdir(INVOICE_DIR)

    base_names = {}

    for file in files:

        name, ext = os.path.splitext(file)

        ext = ext.lower()

        if ext not in IMAGE_EXTENSIONS and ext != PDF_EXTENSION:
            continue

        if name not in base_names:
            base_names[name] = []

        base_names[name].append(ext)

    for name, exts in base_names.items():

        for img_ext in IMAGE_EXTENSIONS:
            if img_ext in exts:
                return os.path.join(INVOICE_DIR, name + img_ext)

        if PDF_EXTENSION in exts:
            return os.path.join(INVOICE_DIR, name + PDF_EXTENSION)

    return None


# -------------------------------------------------
# PROCESS INVOICE
# -------------------------------------------------

def process_invoice():

    invoice_file = get_invoice_file()

    if not invoice_file:
        print("❌ No invoice found")
        return

    print(f"[PROCESSING] {invoice_file}")

    text_file = extract_text(invoice_file)

    json_data = convert_text_to_json(text_file)

    invoice_number = "unknown"

    try:
        invoice_number = json_data["INVOICE DETAILS"]["invoice_no"]

    # sanitize filename
        invoice_number = re.sub(r'[\\/*?:"<>|]', "_", invoice_number)

    except:
        pass

    json_file = os.path.join(
        OUTPUT_DIR,
        f"{invoice_number}.json"
    )

    with open(json_file, "w", encoding="utf-8") as jf:
        json.dump(json_data, jf, indent=4)

    print(f"[JSON OUTPUT] {json_file}")




# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    process_invoice()