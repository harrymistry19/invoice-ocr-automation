import os
import re
import json
import pytesseract
from PIL import Image
from pdf2image import convert_from_path


# ======================================================
# CONFIGURATION
# ======================================================

INPUT_FOLDER = "invoices/chartered"
OUTPUT_FOLDER = "output/chartered"

TEXT_OUTPUT_FILE = os.path.join(OUTPUT_FOLDER, "demo_text.txt")

os.makedirs(OUTPUT_FOLDER, exist_ok=True)


# ======================================================
# OCR FUNCTIONS  (UNCHANGED)
# ======================================================

def ocr_image(image_path):
    image = Image.open(image_path)
    return pytesseract.image_to_string(image)


def ocr_pdf(pdf_path):
    pages = convert_from_path(pdf_path)
    full_text = ""

    for page in pages:
        full_text += pytesseract.image_to_string(page) + "\n"

    return full_text


# ======================================================
# TEXT CLEANING
# ======================================================

def clean_ocr_text(raw_text):

    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")

    lines = [line.strip() for line in text.split("\n")]
    lines = [line for line in lines if line]

    text = "\n".join(lines)
    text = re.sub(r"[ \t]+", " ", text)

    return text.strip()


# ======================================================
# SECTION 1 - COMPANY DETAILS
# ======================================================

def format_company_details(cleaned_text):

    anchor = "Tax Invoice"

    if anchor in cleaned_text:
        cleaned_text = cleaned_text[cleaned_text.index(anchor):].strip()

    section = """
==============================
SECTION 1: COMPANY DETAILS
==============================

Company Name : Chartered Information Systems Pvt. Ltd.
Address : Near Lata Mangeshkar Garden, Bhandara Road
City : Nagpur
State : Maharashtra
Pincode : 440035
State Code : 27
CIN : U72900MH2002PTC135191
GSTIN : 27AACCC1596Q1Z2
UDYAM No. : UDYAM-MH-20-0056161
Phone : 0712-6638888
Email : gsp@taxpro.co.in
Website : www.taxpro.co.in
"""

    return section.strip(), cleaned_text


# ======================================================
# SECTION 2 - INVOICE DETAILS
# ======================================================

def format_invoice_details(text):

    invoice_no = ""
    invoice_date = ""
    gstin = ""
    payment_ref = ""
    payment_date = ""
    payment_mode = ""
    purchase_order = ""
    reverse_charge = ""

    match = re.search(r"Invoice\s*No\.?\s*([A-Z0-9]+)", text)
    if match:
        invoice_no = match.group(1)

    match = re.search(r"Invoice\s*Date\s*([\d\-]{10})", text)
    if match:
        invoice_date = match.group(1)

    match = re.search(r"GSTIN\s*([0-9A-Z]{15})", text)
    if match:
        gstin = match.group(1)

    match = re.search(
        r"Payment\s*Ref\.?\s*No\.?\s*(.*?)\s*(?=Invoice\s*Date|Payment\s*Date)",
        text,
        re.DOTALL,
    )
    if match:
        payment_ref = match.group(1).strip()

    match = re.search(r"Payment\s*Date\s*([\d\-]{10})", text)
    if match:
        payment_date = match.group(1)

    match = re.search(r"Payment\s*Mode\s*([A-Za-z\-]+)", text)
    if match:
        payment_mode = match.group(1)

    match = re.search(
        r"Purchase\s*Order\s*No\.?\s*(.*?)\s*(?=Reverse\s*Charge)",
        text,
        re.DOTALL,
    )
    if match:
        purchase_order = match.group(1).strip()

    match = re.search(r"Reverse\s*Charge\s*(Yes|No)", text)
    if match:
        reverse_charge = match.group(1)

    if "Tax Invoice" in text and "e-Invoice" in text:
        start = text.index("Tax Invoice")
        end = text.index("e-Invoice")
        text = text[:start] + text[end:]

    section = f"""
==============================
SECTION 2: INVOICE DETAILS
==============================

Invoice Number        : {invoice_no}
Invoice Date          : {invoice_date}
GSTIN                 : {gstin}
Payment Ref No        : {payment_ref}
Payment Date          : {payment_date}
Payment Mode          : {payment_mode}
Purchase Order Number : {purchase_order}
Reverse Charge        : {reverse_charge}
"""

    return section.strip(), text.strip()


# ======================================================
# SECTION 3 - E-INVOICE DETAILS
# ======================================================

def format_einvoice_details(text):

    irn_number = ""
    ack_number = ""
    ack_date = ""
    eway_bill_number = ""
    eway_bill_date = ""
    eway_valid_till = ""

    match = re.search(r"IRN\s*([A-Za-z0-9\/\-]+)", text)
    if match:
        irn_number = match.group(1)

    match = re.search(r"Ack\.?\s*No\.?\s*([\d ]+)", text)
    if match:
        ack_number = match.group(1).replace(" ", "")

    match = re.search(r"Ack\.?\s*Date\s*([\d\-]{10})", text)
    if match:
        ack_date = match.group(1)

    match = re.search(r"Way\s*Bill\s*No\.?\s*(\d+)", text)
    if match:
        eway_bill_number = match.group(1)

    match = re.search(r"Way\s*Bill\s*Date\s*([\d\-]{10})", text)
    if match:
        eway_bill_date = match.group(1)

    match = re.search(r"Valid\s*Till\s*([\d\-]{10})", text)
    if match:
        eway_valid_till = match.group(1)

    if "e-Invoice / e-Way Bill Details" in text and "Billing Address" in text:
        start = text.index("e-Invoice / e-Way Bill Details")
        end = text.index("Billing Address")
        text = text[:start] + text[end:]

    section = f"""
==============================
SECTION 3: E-INVOICE DETAILS
==============================

IRN Number           : {irn_number}
Ack Number           : {ack_number}
Ack Date             : {ack_date}
E-Way Bill Number    : {eway_bill_number}
E-Way Bill Date      : {eway_bill_date}
E-Way Bill Valid Till: {eway_valid_till}
"""

    return section.strip(), text.strip()


# ======================================================
# SECTION 4 - BILLING DETAILS
# ======================================================

def format_billing_details(text):

    customer_name = ""
    gstin_uid = ""
    address = ""
    city = ""
    pincode = ""
    state = ""
    state_code = ""
    phone = ""

    start_keyword = "Billing Address"
    end_keyword = "SN Description"

    if start_keyword not in text:
        return "", text

    start = text.index(start_keyword)
    end = text.index(end_keyword)

    block = text[start:end]
    remaining_text = text[:start] + text[end:]

    lines = block.split("\n")

    for line in lines:

        if line.startswith("Name "):
            value = line.replace("Name", "").strip()
            customer_name = value[:len(value)//2].strip()

        elif "GSTIN" in line:
            match = re.search(r"([0-9A-Z]{15})", line)
            if match:
                gstin_uid = match.group(1)

        elif line.strip().startswith("Address"):
            value = line.replace("Address", "").strip()
            address = value[:len(value)//2].strip()

        elif "City-PIN" in line:
            match = re.search(r"City-PIN\s+([A-Za-z ]+)\s*-\s*(\d{6})", line)
            if match:
                city = match.group(1)
                pincode = match.group(2)

        elif line.strip().startswith("State"):
            match = re.search(r"State\s+([A-Za-z]+)\s+State\s*Code\s*:\s*(\d+)", line)
            if match:
                state = match.group(1)
                state_code = match.group(2)

        elif "Phone" in line:
            match = re.search(r"(\d{10,12})", line)
            if match:
                phone = match.group(1)

    section = f"""
==============================
SECTION 4: BILLING DETAILS
==============================

Customer Name : {customer_name}
GSTIN / UID   : {gstin_uid}
Address       : {address}
City          : {city}
Pincode       : {pincode}
State         : {state}
State Code    : {state_code}
Phone / Mobile: {phone}
"""

    return section.strip(), remaining_text.strip()


# ======================================================
# SECTION 5 - MATERIAL DETAILS
# ======================================================

def format_material_details(text):

    start_keyword = "SN Description"
    end_keyword = "Note / Remark"

    if start_keyword not in text:
        return "", text

    start = text.index(start_keyword)
    end = text.index(end_keyword)

    block = text[start:end]
    remaining_text = text[:start] + text[end:]

    lines = block.split("\n")

    items = []

    for line in lines:

        if re.match(r"^\d+\s", line):

            parts = line.split()

            item = {
                "sr_no": parts[0],
                "description": " ".join(parts[1:-8]),
                "quantity": parts[-8],
                "rate": parts[-7],
                "discount": parts[-6],
                "taxable_value": parts[-5],
                "gst_percent": parts[-4],
                "cess": parts[-3],
                "igst": parts[-2],
                "total_amount": parts[-1],
                "hsn": "",
            }

            items.append(item)

        elif "HSN" in line and items:

            match = re.search(r"HSN\s*:\s*(\d+)", line)

            if match:
                items[-1]["hsn"] = match.group(1)

    section = """
==============================
SECTION 5: MATERIAL DETAILS
==============================
"""

    for i, item in enumerate(items, 1):

        section += f"""

Item {i}
  S.No         : {item['sr_no']}
  Description  : {item['description']}
  HSN Code     : {item['hsn']}
  Quantity     : {item['quantity']}
  Rate         : {item['rate']}
  Discount     : {item['discount']}
  Tax (GST %)  : {item['gst_percent']}
  Taxable Value: {item['taxable_value']}
  CESS         : {item['cess']}
  IGST         : {item['igst']}
  Total Amount : {item['total_amount']}
"""

    return section.strip(), remaining_text.strip()


# ======================================================
# SECTION 6 - BANKING DETAILS
# ======================================================

def format_banking_details(text):

    bank_name = ""
    address = ""
    account_type = ""
    account_number = ""
    ifsc_code = ""

    if "Bank Details" not in text:
        return "", text

    start = text.index("Bank Details")
    end = text.index("Corporate Office")

    block = text[start:end]
    remaining_text = text[:start] + text[end:]

    match = re.search(r"IFSC\s*:\s*([A-Z0-9]+)", block)
    if match:
        ifsc_code = match.group(1)

    match = re.search(r"A.?C\s*No\.?\s*([\d ]+)", block)
    if match:
        account_number = match.group(1).replace(" ", "")

    parts = block.split(",")

    if parts:
        bank_name = parts[0].replace("Bank Details", "").strip()

    section = f"""
==============================
SECTION 6: BANKING DETAILS
==============================

Bank Name      : {bank_name}
Address        : {address}
Account Type   : {account_type}
Account Number : {account_number}
IFSC Code      : {ifsc_code}
"""

    return section.strip(), remaining_text.strip()


# ======================================================
# SECTION 7 - TOTAL AMOUNT
# ======================================================

def format_total_amount(text):

    total_taxable = ""
    total_tax = ""
    gross_amount = ""
    net_amount = ""

    match = re.search(r"Total\s*Taxable\s*Value\s*([\d,]+\.\d+)", text)
    if match:
        total_taxable = match.group(1)

    match = re.search(r"Total\s*Tax\s*([\d,]+\.\d+)", text)
    if match:
        total_tax = match.group(1)

    match = re.search(r"Gross\s*Amount\s*([\d,]+\.\d+)", text)
    if match:
        gross_amount = match.group(1)

    match = re.search(r"Net\s*Amount\s*([\d,]+\.\d+)", text)
    if match:
        net_amount = match.group(1)

    section = f"""
==============================
SECTION 7: TOTAL AMOUNT
==============================

Total Taxable Amount : {total_taxable}
Total Tax            : {total_tax}
Gross Amount         : {gross_amount}
Net Amount           : {net_amount}
"""

    return section.strip(), text.strip()


# ======================================================
# TEXT TO JSON CONVERSION
# ======================================================

def convert_text_to_json(txt_file_path):

    if not os.path.exists(txt_file_path):
        raise FileNotFoundError(txt_file_path)

    with open(txt_file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    data = {}
    current_section = None

    for line in lines:

        line = line.strip()

        if line.startswith("SECTION"):

            cleaned_section = re.sub(r"SECTION\s*\d+\s*:\s*", "", line).strip()
            current_section = cleaned_section.upper()

            data[current_section] = {}
            continue

        if not current_section or not line:
            continue

        kv = re.match(r"(.+?)\s*:\s*(.+)", line)

        if kv:
            key = kv.group(1).strip()
            value = kv.group(2).strip()

            data[current_section][key] = value

    return data


# ======================================================
# PROCESS SINGLE INVOICE
# ======================================================

def process_invoice():

    files = os.listdir(INPUT_FOLDER)

    images = [f for f in files if f.lower().endswith((".png", ".jpg", ".jpeg"))]
    pdfs = [f for f in files if f.lower().endswith(".pdf")]

    invoice_file = None

    if images:
        invoice_file = images[0]
    elif pdfs:
        invoice_file = pdfs[0]
    else:
        raise FileNotFoundError("No invoice found")

    invoice_path = os.path.join(INPUT_FOLDER, invoice_file)

    # OCR
    if invoice_file.lower().endswith(".pdf"):
        extracted_text = ocr_pdf(invoice_path)
    else:
        extracted_text = ocr_image(invoice_path)

    cleaned = clean_ocr_text(extracted_text)

    s1, t = format_company_details(cleaned)
    s2, t = format_invoice_details(t)
    s3, t = format_einvoice_details(t)
    s4, t = format_billing_details(t)
    s5, t = format_material_details(t)
    s6, t = format_banking_details(t)
    s7, t = format_total_amount(t)

    final_text = "\n\n".join([s1, s2, s3, s4, s5, s6, s7])

    with open(TEXT_OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(final_text)

    print("✅ Text extracted")

    data = convert_text_to_json(TEXT_OUTPUT_FILE)

    invoice_number = data["INVOICE DETAILS"].get("Invoice Number", "invoice")

    json_path = os.path.join(OUTPUT_FOLDER, f"{invoice_number}.json")

    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump(data, jf, indent=4)

    print("✅ JSON generated:", json_path)

    return json_path


# ======================================================
# ENTRY POINT
# ======================================================

if __name__ == "__main__":

    process_invoice()