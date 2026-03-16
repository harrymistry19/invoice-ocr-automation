import os
import pytesseract
from PIL import Image
from pdf2image import convert_from_path
import cv2
import numpy as np
import re
import json


# =============================
# FOLDERS
# =============================

INPUT_FOLDER = "invoices/colourtex"
OUTPUT_FOLDER = "output/colourtex"

TEXT_OUTPUT_FILE = os.path.join(OUTPUT_FOLDER, "demo_text.txt")

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

TESS_CONFIG = "--oem 3 --psm 6"


# =============================
# Image preprocessing
# =============================

def preprocess_image(pil_img):

    img = np.array(pil_img)

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    gray = cv2.medianBlur(gray, 3)

    return gray


# =============================
# OCR for image
# =============================

def ocr_image(file_path):

    image = Image.open(file_path)

    processed = preprocess_image(image)

    text = pytesseract.image_to_string(processed, config=TESS_CONFIG)

    return text


# =============================
# OCR for PDF
# =============================

def ocr_pdf(file_path):

    text = ""

    pages = convert_from_path(file_path, dpi=400)

    for page_number, page in enumerate(pages, start=1):

        processed = preprocess_image(page)

        page_text = pytesseract.image_to_string(processed, config=TESS_CONFIG)

        text += f"\n\n----- PAGE {page_number} -----\n\n"
        text += page_text

    return text


# =============================
# Clean OCR Text
# =============================

def clean_ocr_text(text):

    lines = text.splitlines()

    cleaned_lines = []

    for line in lines:

        line = line.strip()

        if line:
            cleaned_lines.append(line)

    return cleaned_lines


# ==========================================================
# FORMAT FUNCTIONS
# (Copied EXACTLY from extract_colourtex.py)
# ==========================================================


def format_company_details(cleaned_lines):

    section = """
==============================
SECTION 1: COMPANY DETAILS
==============================

Company Name : COLOURTEX INDUSTRIES PVT. LTD.
Address : Block No. 58 / 56-7, At & Post Vareli
Taluka : Palsana
City : Surat
State : Gujarat
Pincode : 394327
State Code : 24
PAN : AABCP6359B
GSTIN : 24AABCP6359B1Z0
CIN : U24231GJ1989PTC012922
Phone : 9925100255, 9909300255
Email : sales.kadodara@colourtex.co.in
"""

    # Convert cleaned lines to single text
    cleaned_text = "\n".join(cleaned_lines)

    # Anchor where invoice section begins
    anchor = "Invoice No"

    if anchor in cleaned_text:
        cleaned_text = cleaned_text[cleaned_text.index(anchor):].strip()

    return section.strip(), cleaned_text


# ----------------------------------------------------------

def format_invoice_details(text):

    invoice_no = ""
    invoice_date = ""
    order_no = ""
    order_date = ""
    irn_no = ""
    ack_no = ""
    ack_date = ""

    # Invoice number
    match = re.search(r'Invoice\s*No\.?\s*[:\-]?\s*(\d+)', text, re.I)
    if match:
        invoice_no = match.group(1)

    # Order number
    match = re.search(r'Order\s*No\.?\s*[:\-]?\s*([A-Z0-9]+)', text, re.I)
    if match:
        order_no = match.group(1)

    # Dates
    dates = re.findall(r'\d{2}\.\d{2}\.\d{4}', text)

    if len(dates) >= 2:
        sorted_dates = sorted(dates)
        order_date = sorted_dates[0]
        invoice_date = sorted_dates[-1]

    # IRN number (very long hash)
    match = re.search(r'IRN\s*No\.?\s*[:\-]?\s*([a-zA-Z0-9]{30,})', text, re.I)
    if match:
        irn_no = match.group(1)

    # Ack number
    match = re.search(r'Ack\.?\s*No\.?\s*[:\-]?\s*(\d+)', text, re.I)
    if match:
        ack_no = match.group(1)

    # Ack date
    match = re.search(r'Ack\.?\s*Date\.?\s*[:\-]?\s*(\d{2}\.\d{2}\.\d{4})', text, re.I)
    if match:
        ack_date = match.group(1)

    section = f"""
==============================
SECTION 2: INVOICE DETAILS
==============================

Invoice No : {invoice_no}
Invoice Date : {invoice_date}
Order No : {order_no}
Order Date : {order_date}
IRN No : {irn_no}
Ack No : {ack_no}
Ack Date : {ack_date}
"""

    # Trim invoice header
    anchor = "Sold To"

    if anchor in text:
        text = text[text.index(anchor):].strip()

    return section.strip(), text


# ----------------------------------------------------------
# (All remaining format_* functions remain EXACTLY SAME)
# ----------------------------------------------------------

# >>> YOU WILL PASTE THE FOLLOWING EXACT FUNCTIONS HERE
#
# format_buyer_details
# format_material_details
# format_transportation_details
# format_amount_details
# format_banking_details
#
# (Do NOT modify them)

def format_buyer_details(text):

    import re

    lines = text.split("\n")

    buyer_lines = []
    capture = False

    for line in lines:

        if "Sold To" in line:
            capture = True

        if capture:
            buyer_lines.append(line.strip())

        if "Product Description" in line:
            break

    sold_to = ""
    buyer_name = ""
    address = ""
    city = ""
    gstin = ""
    pan = ""
    cin = ""

    for line in buyer_lines:

        clean_line = line.replace("|", "").strip()

        # Sold To code
        if "Sold To" in clean_line:
            parts = clean_line.split(":")
            if len(parts) > 1:
                sold_to = parts[1].strip()

        # Buyer name
        if "INDUSTRIES" in clean_line:
            buyer_name = clean_line

        # Address
        if "BLOCK" in clean_line or "VILLAGE" in clean_line:
            address = clean_line

        # City
        if "SURAT" in clean_line:
            city = "SURAT"

        # GSTIN
        gstin_match = re.search(r'[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][A-Z0-9]Z[A-Z0-9]', clean_line)
        if gstin_match:
            gstin = gstin_match.group()

        # PAN
        pan_match = re.search(r'[A-Z]{5}[0-9]{4}[A-Z]', clean_line)
        if pan_match:
            pan = pan_match.group()

        # CIN
        cin_match = re.search(r'U[0-9A-Z]{15,}', clean_line)
        if cin_match:
            cin = cin_match.group()

    section = f"""
==============================
SECTION 3: BUYER DETAILS
==============================

Sold To : {sold_to}
Buyer Name : {buyer_name}
Address : {address}
City : {city}
GSTIN : {gstin}
PAN : {pan}
CIN : {cin}
"""

    # Trim buyer section
    anchor = "Product Description"

    if anchor in text:
        text = text[text.index(anchor):].strip()

    return section.strip(), text


def format_material_details(text):

    import re

    sr_no = 1
    product = ""
    hsn = ""
    no_of_pkg = ""
    avg_content = ""
    qty = ""
    rate = ""
    amount = ""

    lines = text.split("\n")

    for line in lines:

        hsn_match = re.search(r'\b\d{8}\b', line)

        if hsn_match:

            clean_line = line.replace("|", " ").replace("_", " ")

            hsn = hsn_match.group()

            # Product description
            product = clean_line.split(hsn)[0].strip()

            # Extract numbers AFTER HSN
            after_hsn = clean_line.split(hsn)[1]

            numbers = re.findall(r'\d+\.\d+|\d{1,3},\d{3}\.\d{2}|\b\d+\b', after_hsn)

            if len(numbers) >= 5:
                no_of_pkg = numbers[0]
                avg_content = numbers[1]
                qty = numbers[2]
                rate = numbers[3]
                amount = numbers[4]

            break

    # Summary calculations
    total_items = sr_no if product else 0
    total_qty = qty
    total_amount = amount

    section = f"""
==============================
SECTION 4: MATERIAL DETAILS
==============================

Sr No : {sr_no}
Product Description : {product}
HSN Code : {hsn}
No Of Package : {no_of_pkg}
Avg Content Per Pkg : {avg_content}
Total Quantity : {qty}
Rate : {rate}
Amount : {amount}

----------- MATERIAL SUMMARY -----------

Total Items : {total_items}
Total Quantity : {total_qty}
Total Amount : {total_amount}
"""

    # Trim remaining text
    anchor = "Payment within"

    if anchor in text:
        text = text[text.index(anchor):].strip()

    return section.strip(), text


def format_transportation_details(text):

    import re

    delivery_no = ""
    destination = ""
    mode_of_transport = ""
    vehicle_no = ""
    transporter_name = ""
    eway_bill_no = ""
    eway_bill_date = ""

    # Delivery number (usually 8 digits)
    match = re.search(r'\b\d{8}\b', text)
    if match:
        delivery_no = match.group()

    # Destination
    match = re.search(r'Destination\s*[:>\-]?\s*([A-Za-z ]*)', text, re.I)
    if match:
        destination = match.group(1).strip()

    # Mode of transport + vehicle number
    match = re.search(r'Mode\s*Of\s*Transport\s*[:\-]?\s*([A-Z]+)\s*([A-Z0-9]+)', text, re.I)
    if match:
        mode_of_transport = match.group(1)
        vehicle_no = match.group(2)

    # Transporter name
    match = re.search(r'Transpoter\s*Name\s*[:\-]?\s*([A-Za-z0-9 ]+)', text, re.I)
    if match:
        transporter_name = match.group(1).strip()

    # E-way bill number and date
    match = re.search(r'(\d{12})\s*(\d{2}\.\d{2}\.\d{4})', text)
    if match:
        eway_bill_no = match.group(1)
        eway_bill_date = match.group(2)

    section = f"""
==============================
SECTION 5: TRANSPORTATION DETAILS
==============================

Delivery No : {delivery_no}
Destination : {destination}
Mode Of Transport : {mode_of_transport}
Vehicle No : {vehicle_no}
Transporter Name : {transporter_name}
E-Way Bill No : {eway_bill_no}
E-Way Bill Date : {eway_bill_date}
"""

    # Trim remaining text
    anchor = "Discount"

    if anchor in text:
        text = text[text.index(anchor):].strip()

    return section.strip(), text


def format_amount_details(text):

    import re

    discount = ""
    taxable_value = ""
    cgst = ""
    sgst = ""
    final_total = ""
    total_words = ""

    lines = text.split("\n")

    for line in lines:

        clean_line = line.replace(",", "")

        # Discount
        if "Discount" in line:
            vals = re.findall(r'\d+\.\d{2}', clean_line)
            if vals:
                discount = vals[-1]

        # Taxable Value
        if "Taxable" in line:
            vals = re.findall(r'\d{1,3},\d{3}\.\d{2}|\d+\.\d{2}', line)
            if vals:
                taxable_value = vals[-1]

        # CGST
        if "CGST" in line:
            vals = re.findall(r'\d+\.\d{2}', clean_line)
            if vals:
                cgst = vals[-1]

        # SGST
        if "SGST" in line:
            vals = re.findall(r'\d+\.\d{2}', clean_line)
            if vals:
                sgst = vals[-1]

        # Final total
        if "Rupees" in line and "-" in line:
            match = re.search(r'(\d{1,3},\d{3}\.\d{2})', line)
            if match:
                final_total = match.group(1)

        # Total value in words
        if "Total Value" in line and "Rupees" in line:
            match = re.search(r'Total Value\s*:\s*([A-Z\s]+?)\s*Rupees', line)
            if match:
                total_words = match.group(1).strip()

    section = f"""
==============================
SECTION 6: AMOUNT DETAILS
==============================

Discount : {discount}
Taxable Value : {taxable_value}
CGST : {cgst}
SGST : {sgst}
Final Invoice Total : {final_total}
Total Value In Words : {total_words}
"""

    # Trim text for banking section
    anchor = "For Electronic payment"

    if anchor in text:
        text = text[text.index(anchor):].strip()

    return section.strip(), text


def format_banking_details(text):

    import re

    virtual_ac = ""
    bank_name = ""
    branch = ""
    ifsc = ""
    prepared_by = ""
    authorized_signatory = ""

    # Virtual Account Number
    match = re.search(r'Virtual\s*A/?c\s*No\s*([A-Z0-9]+)', text, re.I)
    if match:
        virtual_ac = match.group(1)

    # Bank Name
    match = re.search(r'Electronic\s*Payment\s*:\s*([A-Za-z\s]+Bank\s*Ltd)', text, re.I)
    if match:
        bank_name = match.group(1).strip()

    # Branch (usually appears after bank name line)
    match = re.search(r'Bank\s*Ltd[, ]*\s*([A-Za-z ]+)', text)
    if match:
        branch = match.group(1).strip()

    # IFSC Code
    match = re.search(r'IFSC.*?:\s*([A-Z0-9]+)', text)
    if match:
        ifsc = match.group(1)

    # Prepared By
    match = re.search(r'Prepared\s*by\s*:\s*([A-Z ]+)', text)
    if match:
        prepared_by = match.group(1).strip()

    # Authorized Signatory
    match = re.search(r'Authorized\s*Signatory\s*:\s*([A-Z ]+)', text)
    if match:
        authorized_signatory = match.group(1).strip()

    section = f"""
==============================
SECTION 7: BANKING DETAILS
==============================

Virtual Account No : {virtual_ac}
Bank Name : {bank_name}
Branch : {branch}
IFSC Code : {ifsc}
Prepared By : {prepared_by}
Authorized Signatory : {authorized_signatory}
"""

    return section.strip(), text


# ==========================================================
# TEXT EXTRACTION PIPELINE
# ==========================================================

def run_extract_text(invoice_path):

    file_name = os.path.basename(invoice_path)
    name, ext = os.path.splitext(file_name)
    ext = ext.lower()

    print(f'Processing invoice "{file_name}"')

    if ext in [".jpg", ".jpeg", ".png"]:
        raw_text = ocr_image(invoice_path)

    elif ext == ".pdf":
        raw_text = ocr_pdf(invoice_path)

    else:
        raise ValueError("Unsupported file format")

    cleaned_lines = clean_ocr_text(raw_text)

    company_section, remaining_text = format_company_details(cleaned_lines)

    invoice_section, remaining_text = format_invoice_details(remaining_text)

    buyer_section, remaining_text = format_buyer_details(remaining_text)

    material_section, remaining_text = format_material_details(remaining_text)

    transport_section, remaining_text = format_transportation_details(remaining_text)

    amount_section, remaining_text = format_amount_details(remaining_text)

    banking_section, remaining_text = format_banking_details(remaining_text)

    formatted_text = (
        company_section
        + "\n\n"
        + invoice_section
        + "\n\n"
        + buyer_section
        + "\n\n"
        + material_section
        + "\n\n"
        + transport_section
        + "\n\n"
        + amount_section
        + "\n\n"
        + banking_section
    )

    with open(TEXT_OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(formatted_text)

    print(f"Text output created @ {TEXT_OUTPUT_FILE}")

    return TEXT_OUTPUT_FILE


# ==========================================================
# TEXT → JSON CONVERSION
# ==========================================================

def convert_text_to_json(txt_file_path):

    if not txt_file_path or not os.path.exists(txt_file_path):
        raise FileNotFoundError(txt_file_path)

    with open(txt_file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    data = {}
    current_section = None
    in_material_summary = False

    for line in lines:

        line = line.strip()

        if not line:
            continue

        section_match = re.search(
            r"(COMPANY DETAILS|INVOICE DETAILS|BUYER DETAILS|MATERIAL DETAILS|TRANSPORTATION DETAILS|AMOUNT DETAILS|BANKING DETAILS)",
            line,
        )

        if section_match:
            current_section = section_match.group(1)
            data[current_section] = {}
            in_material_summary = False
            continue

        if "MATERIAL SUMMARY" in line:
            data[current_section]["MATERIAL SUMMARY"] = {}
            in_material_summary = True
            continue

        if not current_section:
            continue

        kv = re.match(r"(.+?)\s*:\s*(.+)", line)

        if kv:

            key = kv.group(1).strip()
            value = kv.group(2).strip()

            if in_material_summary:
                data[current_section]["MATERIAL SUMMARY"][key] = value
            else:
                data[current_section][key] = value

    invoice_number = data.get("INVOICE DETAILS", {}).get("Invoice No", "unknown")

    json_path = os.path.join(OUTPUT_FOLDER, f"{invoice_number}.json")

    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump(data, jf, indent=4)

    print(f"JSON created @ {json_path}")

    return json_path


# ==========================================================
# FIND INVOICE (Image priority over PDF)
# ==========================================================

def get_invoice_file():

    files = os.listdir(INPUT_FOLDER)

    images = [f for f in files if f.lower().endswith((".jpg", ".jpeg", ".png"))]
    pdfs = [f for f in files if f.lower().endswith(".pdf")]

    if images:
        return os.path.join(INPUT_FOLDER, images[0])

    if pdfs:
        return os.path.join(INPUT_FOLDER, pdfs[0])

    return None


# ==========================================================
# MAIN PROCESSOR
# ==========================================================

def run_colourtex_processor():

    invoice_path = get_invoice_file()

    if not invoice_path:
        raise FileNotFoundError("No invoice found in invoices/colourtex")

    txt_file = run_extract_text(invoice_path)

    json_file = convert_text_to_json(txt_file)

    return json_file


# ==========================================================
# STANDALONE TEST
# ==========================================================

if __name__ == "__main__":

    run_colourtex_processor()