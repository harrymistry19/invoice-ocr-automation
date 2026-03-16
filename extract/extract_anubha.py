import os
import cv2
import pytesseract
from pdf2image import convert_from_path
import numpy as np
import re
import pdfplumber


# ---------------------------------------------------------
# CONFIG
# ---------------------------------------------------------

IMAGE_EXTENSIONS = [".jpg", ".jpeg", ".png"]
PDF_EXTENSIONS = [".pdf"]

INPUT_DIR = os.path.join("invoices", "anubha")
OUTPUT_DIR = os.path.join("output", "anubha")


# ---------------------------------------------------------
# FIND FILE (IMAGE PRIORITY)
# ---------------------------------------------------------

def get_invoice_file():

    if not os.path.exists(INPUT_DIR):
        print("[ERROR] anubha folder not found")
        return None

    files = os.listdir(INPUT_DIR)

    image_file = None
    pdf_file = None

    for file in files:
        ext = os.path.splitext(file)[1].lower()

        if ext in IMAGE_EXTENSIONS:
            image_file = file

        elif ext in PDF_EXTENSIONS:
            pdf_file = file

    if image_file:
        return os.path.join(INPUT_DIR, image_file)

    if pdf_file:
        return os.path.join(INPUT_DIR, pdf_file)

    return None


# ---------------------------------------------------------
# OCR IMAGE
# ---------------------------------------------------------

def ocr_image(path):

    image = cv2.imread(path)

    if image is None:
        return ""

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)[1]

    text = pytesseract.image_to_string(gray, config="--oem 3 --psm 6")

    return text


# ---------------------------------------------------------
# OCR PDF
# ---------------------------------------------------------



def ocr_pdf(path):

    full_text = ""

    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            full_text += page.extract_text() + "\n"

    return full_text


def normalize_text(text):
    # remove weird OCR characters
    text = text.replace("|", " ")
    text = text.replace("_", " ")
    text = text.replace("§", "")
    
    # normalize common OCR mistakes
    text = text.replace("ewey", "eway")
    text = text.replace("jeWay", "eWay")
    
    # collapse multiple spaces
    text = re.sub(r"\s+", " ", text)
    
    return text

# ---------------------------------------------------------
# SECTION 1 – COMPANY DETAILS
# ---------------------------------------------------------
def format_company_details(ocr_text):

    lines = []

    lines.append("========== COMPANY DETAILS ==========")
    lines.append("Company Name : Anubha Polyweaves Pvt Ltd")
    lines.append("Address      : Office Building 4th & 5th Floor,")
    lines.append("               Block No.468 NH No.8,")
    lines.append("               Sachin-Palsana Road,")
    lines.append("               Surat-394315, Gujarat, India")
    lines.append("GST No       : 24AABCA9837B1ZY")
    lines.append("PAN No       : AABCA9837B")
    lines.append("CIN No       : U17110GJ1992PTC017009")
    lines.append("Phone        : +91-98241-11260")
    lines.append("Email        : info@anubhapolyweaves.com")
    lines.append("")

    formatted_section = "\n".join(lines)

    # DO NOT CUT HERE
    return formatted_section, ocr_text


# ---------------------------------------------------------
# SECTION 2 – ACKNOWLEDGEMENT / E-WAY DETAILS
# ---------------------------------------------------------

def format_ack_details(ocr_text):

    text = ocr_text

    ack_no = ""
    ack_date = ""
    irn = ""
    eway_no = ""
    eway_date = ""
    valid_upto = ""

    # Ack No
    ack_match = re.search(r"Ack\.?\s*No\s*[:\-]?\s*([0-9\s]+)", text, re.IGNORECASE)
    if ack_match:
        ack_no = ack_match.group(1).strip()

    # Ack Date
    ack_date_match = re.search(r"Ack\.?\s*Date\s*[:\-]?\s*([0-9/]+)", text, re.IGNORECASE)
    if ack_date_match:
        ack_date = ack_date_match.group(1).strip()

    # IRN (long hex string near IRN word)
    irn_match = re.search(r"IRN[^a-fA-F0-9]*([a-fA-F0-9]{20,})", text)
    if irn_match:
        irn = irn_match.group(1)

    # E-Way Bill No (handle OCR mistakes like ewey)
    eway_match = re.search(r"[eE]\w*\s*Bill\s*No\s*([0-9]+)", text)
    if eway_match:
        eway_no = eway_match.group(1)

    # E-Way Bill Date
    eway_date_match = re.search(r"[eE]\w*\s*Bill\s*Date\s*[:=\-]?\s*([0-9:\-\s]+)", text)
    if eway_date_match:
        eway_date = eway_date_match.group(1).strip()

    # Valid Upto
    valid_match = re.search(r"Valid\s*Upto\s*([0-9:\-\s]+)", text, re.IGNORECASE)
    if valid_match:
        valid_upto = valid_match.group(1).strip()

    lines = []
    lines.append("========== ACKNOWLEDGEMENT / E-WAY DETAILS ==========")
    lines.append(f"Ack No        : {ack_no}")
    lines.append(f"Ack Date      : {ack_date}")
    lines.append(f"IRN           : {irn}")
    lines.append(f"E-Way Bill No : {eway_no}")
    lines.append(f"E-Way Date    : {eway_date}")
    lines.append(f"Valid Upto    : {valid_upto}")
    lines.append("")

    formatted_section = "\n".join(lines)

    # Remove ONLY extracted labelled parts
    cleaned_text = ocr_text

    patterns = [
        r"Ack\.?\s*No\s*[0-9\s]+",
        r"Ack\.?\s*Date\s*[:\-]?\s*[0-9/]+",
        r"IRN[^a-fA-F0-9]*[a-fA-F0-9]{20,}",
        r"[eE]\w*\s*Bill\s*No\s*[0-9]+",
        r"[eE]\w*\s*Bill\s*Date\s*[:=\-]?\s*[0-9:\-\s]+",
        r"Valid\s*Upto\s*[0-9:\-\s]+"
    ]

    for pattern in patterns:
        cleaned_text = re.sub(pattern, "", cleaned_text, flags=re.IGNORECASE)

    return formatted_section, cleaned_text



# ---------------------------------------------------------
# SECTION 3 – INVOICE DETAILS (DYNAMIC)
# ---------------------------------------------------------

def format_invoice_details(ocr_text):

    bill_no = ""
    bill_date = ""
    transporter = ""
    vehicle_no = ""
    lr_no = ""
    po_no = ""
    pos = ""

    lines = ocr_text.splitlines()

    for line in lines:
        clean = line.strip()

        if "Bill No" in clean:
            bill_no = clean.split()[-1]

        elif "Bill Date" in clean:
            bill_date = clean.split()[-1]

        elif "Transporter" in clean:
            transporter = clean.split("Transporter")[-1]
            transporter = transporter.replace(":", "").strip()

        elif "VehicleNo" in clean or "Vehicle No" in clean:
            vehicle_no = clean.split(":")[-1].strip()

        elif clean.startswith("LR No"):
            lr_no = clean.split(":")[-1].strip()

        elif clean.startswith("PO No") or clean.startswith("IPO No"):
            po_no = clean.split(":")[-1].strip()

        elif clean.startswith("Pos"):
            pos = clean.split(":")[-1].strip()

    lines = []
    lines.append("========== INVOICE DETAILS ==========")
    lines.append(f"Bill No     : {bill_no}")
    lines.append(f"Bill Date   : {bill_date}")
    lines.append(f"Transporter : {transporter}")
    lines.append(f"Vehicle No  : {vehicle_no}")
    lines.append(f"LR No       : {lr_no}")
    lines.append(f"PO No       : {po_no}")
    lines.append(f"POS         : {pos}")
    lines.append("")

    return "\n".join(lines), ocr_text


# ---------------------------------------------------------
# SECTION 4 – BUYER DETAILS (UPDATED FOR PDF + IMAGE)
# ---------------------------------------------------------
def format_buyer_details(ocr_text):

    buyer_name = ""
    buyer_address_lines = []
    buyer_gst = ""

    lines = ocr_text.splitlines()
    capture = False

    for line in lines:
        clean = line.strip()

        # Start capturing after BUYER keyword
        if "BUYER" in clean.upper():
            capture = True
            continue

        if capture:

            # 🔥 Updated GST detection (avoid company GST)
            if "GST No" in clean and "AABCA" not in clean:
                buyer_gst = clean.split(":")[-1].strip()
                break   # Stop buyer block after GST

            if not clean:
                continue

            if "Ship To" in clean:
                continue

            buyer_address_lines.append(clean)

    if buyer_address_lines:
        buyer_name = buyer_address_lines[0]
        buyer_address = " ".join(buyer_address_lines[1:])
    else:
        buyer_address = ""

    lines = []
    lines.append("========== BUYER DETAILS ==========")
    lines.append(f"Buyer Name    : {buyer_name}")
    lines.append(f"Buyer Address : {buyer_address}")
    lines.append(f"Buyer GST No  : {buyer_gst}")
    lines.append("")

    return "\n".join(lines), ocr_text


# ---------------------------------------------------------
# SECTION 5 – MATERIAL DETAILS (ANUBHA TEMPLATE FIXED)
# ---------------------------------------------------------

# ---------------------------------------------------------
# SECTION 5 – MATERIAL DETAILS (ROBUST ANUBHA VERSION)
# ---------------------------------------------------------

def format_material_details(ocr_text):

    description = ""
    batch_no = ""
    s_no = ""
    hsn = ""
    quantity = ""
    rate = ""
    taxable = ""
    total_qty = ""
    total_taxable = ""

    text = ocr_text.replace("[", "").replace("]", "")

    # 1️⃣ Extract material row first (most reliable anchor)
    row_match = re.search(
        r"\b(\d+)\s+(\d{6,8})\s+([\d]+\.\d+)\s+([\d]+\.\d+)\s+([\d]+\.\d+)",
        text
    )

    if row_match:
        s_no = row_match.group(1)
        hsn = row_match.group(2)
        quantity = row_match.group(3)
        rate = row_match.group(4)
        taxable = row_match.group(5)

    # 2️⃣ Extract description + batch (search separately)
    desc_match = re.search(
    r"\n([A-Za-z0-9\s\-]+?)\s+Batch\s*No\.?\s*[:\-]?\s*([A-Za-z0-9]+)",
    ocr_text,
    re.IGNORECASE
    )

    if desc_match:
        description = desc_match.group(1).strip()
        batch_no = desc_match.group(2).strip()

    # 3️⃣ Extract Total Taxable Value (use taxable amount repetition)
    total_match = re.search(
        r"Total\s*Taxable\s*Value\s*[:\-]?\s*([\d\.]+)\s+([\d\.]+)",
        text,
        re.IGNORECASE
    )

    if total_match:
        total_qty = total_match.group(1)
        total_taxable = total_match.group(2)
    else:
        # fallback: use row values
        total_qty = quantity
        total_taxable = taxable

    # -------- FORMAT OUTPUT --------

    lines = []
    lines.append("========== MATERIAL DETAILS ==========")
    lines.append(f"S.No         : {s_no}")
    lines.append(f"Description  : {description}")
    lines.append(f"Batch No     : {batch_no}")
    lines.append(f"HSN Code     : {hsn}")
    lines.append(f"Quantity     : {quantity}")
    lines.append(f"Rate         : {rate}")
    lines.append(f"Taxable Value: {taxable}")
    lines.append("")
    lines.append("----- MATERIAL SUMMARY -----")
    lines.append(f"Total Quantity : {total_qty}")
    lines.append(f"Total Taxable  : {total_taxable}")
    lines.append("")

    formatted_section = "\n".join(lines)

    # Remove row and description lines only (safe removal)
    cleaned_text = ocr_text

    if row_match:
        cleaned_text = cleaned_text.replace(row_match.group(0), "")

    if desc_match:
        cleaned_text = cleaned_text.replace(desc_match.group(0), "")

    return formatted_section, cleaned_text


# ---------------------------------------------------------
# SECTION 6 – AMOUNT DETAILS (DYNAMIC – ANUBHA TEMPLATE)
# ---------------------------------------------------------

def format_amount_details(ocr_text):

    text = ocr_text.replace("[", "").replace("]", "")

    cgst_rate = ""
    cgst_amount = ""
    sgst_rate = ""
    sgst_amount = ""
    grand_total = ""
    amount_in_words = ""

    # -------- CGST --------
    cgst_match = re.search(
        r"Central\s+Goods\s+and\s+Service\s+Tax\s+([\d\.]+)%\s+([\d\.]+)",
        text,
        re.IGNORECASE
    )
    if cgst_match:
        cgst_rate = cgst_match.group(1)
        cgst_amount = cgst_match.group(2)

    # -------- SGST --------
    sgst_match = re.search(
        r"State\s+Goods\s+and\s+Service\s+Tax\s+([\d\.]+)%\s+([\d\.]+)",
        text,
        re.IGNORECASE
    )
    if sgst_match:
        sgst_rate = sgst_match.group(1)
        sgst_amount = sgst_match.group(2)

    # -------- Grand Total --------
    grand_match = re.search(
        r"Grand\s+Total\s*([\d\.]+)",
        text,
        re.IGNORECASE
    )
    if grand_match:
        grand_total = grand_match.group(1)

    # -------- Amount in Words --------
    words_match = re.search(
        r"Rs\.?\s*(.*?)\s+Grand\s+Total",
        text,
        re.IGNORECASE
    )
    if words_match:
        amount_in_words = words_match.group(1).strip()

    # -------- FORMAT OUTPUT --------
    lines = []
    lines.append("========== AMOUNT DETAILS ==========")
    lines.append(f"CGST Rate     : {cgst_rate}%")
    lines.append(f"CGST Amount   : {cgst_amount}")
    lines.append(f"SGST Rate     : {sgst_rate}%")
    lines.append(f"SGST Amount   : {sgst_amount}")
    lines.append(f"Grand Total   : {grand_total}")
    lines.append(f"Amount in Words: {amount_in_words}")
    lines.append("")

    formatted_section = "\n".join(lines)

    # Remove extracted lines safely
    cleaned_text = ocr_text

    patterns = [
        r"Central\s+Goods\s+and\s+Service\s+Tax\s+[\d\.]+%\s+[\d\.]+",
        r"State\s+Goods\s+and\s+Service\s+Tax\s+[\d\.]+%\s+[\d\.]+",
        r"Grand\s+Total\s*[\d\.]+",
        r"Rs\.?\s*.*?\s+Grand\s+Total"
    ]

    for pattern in patterns:
        cleaned_text = re.sub(pattern, "", cleaned_text, flags=re.IGNORECASE)

    return formatted_section, cleaned_text


# ---------------------------------------------------------
# SECTION 7 – BANKING DETAILS (DYNAMIC)
# ---------------------------------------------------------

def format_banking_details(ocr_text):

    text = ocr_text.replace("§", "").replace("[", "").replace("]", "")

    bank_name = ""
    account_no = ""
    ifsc_code = ""

    # Bank Name
    bank_match = re.search(
    r"Name\s+of\s+Bank\s*:\s*([A-Za-z\s]+Bank\s+Ltd\.)",
    ocr_text
    )
    if bank_match:
        bank_name = bank_match.group(1).strip()

    # Account Number
    account_match = re.search(
        r"Account\s*No\s*[:\-]?\s*([0-9]+)",
        text,
        re.IGNORECASE
    )
    if account_match:
        account_no = account_match.group(1)

    # IFSC Code
    ifsc_match = re.search(
        r"IFSC\s*Code\s*[:\-]?\s*([A-Z0-9]+)",
        text,
        re.IGNORECASE
    )
    if ifsc_match:
        ifsc_code = ifsc_match.group(1)

    # -------- FORMAT OUTPUT --------

    lines = []
    lines.append("========== BANKING DETAILS ==========")
    lines.append(f"Bank Name   : {bank_name}")
    lines.append(f"Account No  : {account_no}")
    lines.append(f"IFSC Code   : {ifsc_code}")
    lines.append("")

    formatted_section = "\n".join(lines)

    # Remove extracted lines
    cleaned_text = ocr_text

    patterns = [
        r"Name\s+of\s+Bank\s*[:\-]?\s*.+",
        r"Account\s*No\s*[:\-]?\s*[0-9]+",
        r"IFSC\s*Code\s*[:\-]?\s*[A-Z0-9]+"
    ]

    for pattern in patterns:
        cleaned_text = re.sub(pattern, "", cleaned_text, flags=re.IGNORECASE)

    return formatted_section, cleaned_text

# ---------------------------------------------------------
# MAIN EXTRACTION FUNCTION (PROCESS_INVOICE COMPATIBLE)
# ---------------------------------------------------------

def run_extract_text(invoice_path):

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    if not invoice_path or not os.path.exists(invoice_path):
        print("[ERROR] Invalid invoice path")
        return None

    ext = os.path.splitext(invoice_path)[1].lower()

    print(f"[INFO] Processing Anubha Invoice → {invoice_path}")

    if ext in IMAGE_EXTENSIONS:
        ocr_text = ocr_image(invoice_path)

    elif ext in PDF_EXTENSIONS:
        ocr_text = ocr_pdf(invoice_path)

    else:
        print("[ERROR] Unsupported file type")
        return None

    if not ocr_text or not ocr_text.strip():
        print("[ERROR] OCR returned empty text")
        return None

    # ---------- SECTION FORMATTING PIPELINE ----------

    company_section, remaining_text = format_company_details(ocr_text)
    ack_section, remaining_text = format_ack_details(remaining_text)
    invoice_section, remaining_text = format_invoice_details(remaining_text)
    buyer_section, remaining_text = format_buyer_details(remaining_text)
    material_section, remaining_text = format_material_details(remaining_text)
    amount_section, remaining_text = format_amount_details(remaining_text)
    banking_section, remaining_text = format_banking_details(remaining_text)

    final_text = (
        company_section + "\n" +
        ack_section + "\n" +
        invoice_section + "\n" +
        buyer_section + "\n" +
        material_section + "\n" +
        amount_section + "\n" +
        banking_section
    )

    base_name = os.path.splitext(os.path.basename(invoice_path))[0]
    output_file = os.path.join(OUTPUT_DIR, f"{base_name}.txt")

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(final_text)

    print(f"[SUCCESS] Formatted text saved → {output_file}")

    return output_file

