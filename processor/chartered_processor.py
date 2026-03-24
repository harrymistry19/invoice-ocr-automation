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


# ==============================
# Section 1 - Company Details (Static + Header Cleanup)
# ==============================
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


# ==============================
# Section 2 - Invoice Details (Dynamic)
# ==============================

def format_invoice_details(text):
    """
    Extracts dynamic invoice metadata fields
    and removes them from OCR text safely.
    """

    invoice_no = ""
    invoice_date = ""
    gstin = ""
    payment_ref = ""
    payment_date = ""
    payment_mode = ""
    purchase_order = ""
    reverse_charge = ""

    # ----------- FIELD EXTRACTIONS -----------

    # Invoice Number
    match = re.search(r"Invoice\s*No\.?\s*([A-Z0-9]+)", text)
    if match:
        invoice_no = match.group(1)

    # Invoice Date
    match = re.search(r"Invoice\s*Date\s*([\d\-]{10})", text)
    if match:
        invoice_date = match.group(1)

    # GSTIN (Seller GSTIN under Tax Invoice section)
    match = re.search(r"GSTIN\s*([0-9A-Z]{15})", text)
    if match:
        gstin = match.group(1)

    # Payment Ref No (Stop before Invoice Date or Payment Date)
    match = re.search(
        r"Payment\s*Ref\.?\s*No\.?\s*(.*?)\s*(?=Invoice\s*Date|Payment\s*Date)",
        text,
        re.DOTALL,
    )
    if match:
        payment_ref = match.group(1).strip()

    # Payment Date
    match = re.search(r"Payment\s*Date\s*([\d\-]{10})", text)
    if match:
        payment_date = match.group(1)

    # Payment Mode
    match = re.search(r"Payment\s*Mode\s*([A-Za-z\-]+)", text)
    if match:
        payment_mode = match.group(1)

    # Purchase Order No (Stop before Reverse Charge)
    match = re.search(
        r"Purchase\s*Order\s*No\.?\s*(.*?)\s*(?=Reverse\s*Charge)",
        text,
        re.DOTALL,
    )
    if match:
        purchase_order = match.group(1).strip()

    # Reverse Charge
    match = re.search(r"Reverse\s*Charge\s*(Yes|No)", text)
    if match:
        reverse_charge = match.group(1)

    # ----------- REMOVE METADATA BLOCK -----------

    if "Tax Invoice" in text and "e-Invoice" in text:
        start = text.index("Tax Invoice")
        end = text.index("e-Invoice")
        text = text[:start] + text[end:]

    # ----------- FORMAT OUTPUT -----------

    invoice_section = f"""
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

    return invoice_section.strip(), text.strip()


# ==============================
# Section 3 - E-Invoice Details
# ==============================

def format_einvoice_details(text):
    """
    Extracts e-Invoice / e-Way Bill details
    and removes that block from OCR text.
    """

    irn_number = ""
    ack_number = ""
    ack_date = ""
    eway_bill_number = ""
    eway_bill_date = ""
    eway_valid_till = ""

    # ----------- FIELD EXTRACTIONS -----------

    # IRN Number (Long alphanumeric hash)
    match = re.search(r"IRN\s*([A-Za-z0-9\/\-]+)", text)
    if match:
        irn_number = match.group(1)

    # Ack Number
    match = re.search(r"Ack\.?\s*No\.?\s*([\d ]+)", text)
    if match:
        ack_number = match.group(1).replace(" ", "")

    # Ack Date
    match = re.search(r"Ack\.?\s*Date\s*([\d\-]{10})", text)
    if match:
        ack_date = match.group(1)

    # E-Way Bill Number (must contain digits)
    match = re.search(r"Way\s*Bill\s*No\.?\s*(\d+)", text)
    if match:
        eway_bill_number = match.group(1)

    # E-Way Bill Date
    match = re.search(r"Way\s*Bill\s*Date\s*([\d\-]{10})", text)
    if match:
        eway_bill_date = match.group(1)

    # E-Way Bill Valid Till
    match = re.search(r"Valid\s*Till\s*([\d\-]{10})", text)
    if match:
        eway_valid_till = match.group(1)

    # ----------- REMOVE THIS SECTION BLOCK -----------

    if "e-Invoice / e-Way Bill Details" in text and "Billing Address" in text:
        start = text.index("e-Invoice / e-Way Bill Details")
        end = text.index("Billing Address")
        text = text[:start] + text[end:]

    # ----------- FORMAT OUTPUT -----------

    einvoice_section = f"""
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

    return einvoice_section.strip(), text.strip()


# ==============================
# Section 4 - Billing Details
# ==============================

def format_billing_details(text):
    """
    Extracts Billing Details from side-by-side layout.
    Removes entire Billing/Shipping block.
    """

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

    if start_keyword in text and end_keyword in text:
        start = text.index(start_keyword)
        end = text.index(end_keyword)

        block = text[start:end]
        remaining_text = text[:start] + text[end:]
    else:
        return "", text

    lines = block.split("\n")

    for line in lines:

        # ---------------- NAME ----------------
        if line.startswith("Name "):
            value = line.replace("Name", "").strip()
            half_index = len(value) // 2
            customer_name = value[:half_index].strip()

        # ---------------- GSTIN ----------------
        elif "GSTIN" in line:
            match = re.search(r"([0-9A-Z]{15})", line)
            if match:
                gstin_uid = match.group(1)

        # ---------------- ADDRESS ----------------
        elif line.strip().startswith("Address"):
            value = line.replace("Address", "").strip()
            half_index = len(value) // 2
            address = value[:half_index].strip()

        # ---------------- CITY & PIN ----------------
        elif "City-PIN" in line:
            match = re.search(r"City-PIN\s+([A-Za-z ]+)\s*-\s*(\d{6})", line)
            if match:
                city = match.group(1).strip()
                pincode = match.group(2)

        # ---------------- STATE ----------------
        elif line.strip().startswith("State"):
            match = re.search(r"State\s+([A-Za-z]+)\s+State\s*Code\s*:\s*(\d+)", line)
            if match:
                state = match.group(1)
                state_code = match.group(2)

        # ---------------- PHONE ----------------
        elif "Phone" in line:
            match = re.search(r"(\d{10,12})", line)
            if match:
                phone = match.group(1)

    billing_section = f"""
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

    return billing_section.strip(), remaining_text.strip()


# ==============================
# Section 5 - Materials Details
# ==============================

def format_material_details(text):
    """
    Extracts material/item details.
    Supports multiple items.
    Adds dynamic material total summary.
    """

    start_keyword = "SN Description"
    end_keyword = "Note / Remark"

    if start_keyword in text and end_keyword in text:
        start = text.index(start_keyword)
        end = text.index(end_keyword)

        block = text[start:end]
        remaining_text = text[:start] + text[end:]
    else:
        return "", text

    lines = block.split("\n")
    items = []

    for i, line in enumerate(lines):

        line = line.strip()

        # ----------- ITEM ROW (Starts with Serial No) -----------
        if re.match(r"^\d+\s", line):

            parts = line.split()

            total_amt = parts[-1]
            igst = parts[-2]
            cess = parts[-3]
            gst_percent = parts[-4]
            taxable_value = parts[-5]
            discount = parts[-6]
            rate = parts[-7]
            quantity = parts[-8]

            description = " ".join(parts[1:-8])

            item = {
                "sr_no": parts[0],
                "description": description,
                "hsn": "",
                "quantity": quantity,
                "rate": rate,
                "discount": discount,
                "taxable_value": taxable_value,
                "gst_percent": gst_percent,
                "cess": cess,
                "igst": igst,
                "total_amount": total_amt,
            }

            items.append(item)

        # ----------- HSN LINE -----------
        elif "HSN" in line and items:
            match = re.search(r"HSN\s*:\s*(\d+)", line)
            if match:
                items[-1]["hsn"] = match.group(1)

    # ---------------- CALCULATE TOTALS ----------------

    total_quantity = 0.0
    total_taxable = 0.0
    total_igst = 0.0
    grand_total = 0.0

    for item in items:
        total_quantity += float(item["quantity"].replace(",", ""))
        total_taxable += float(item["taxable_value"].replace(",", ""))
        total_igst += float(item["igst"].replace(",", ""))
        grand_total += float(item["total_amount"].replace(",", ""))

    # ---------------- FORMAT OUTPUT ----------------

    material_section = """
==============================
SECTION 5: MATERIAL DETAILS
==============================
"""

    for idx, item in enumerate(items, start=1):

        material_section += f"""

Item {idx}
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

    # ----------- MATERIAL TOTAL SUMMARY -----------

    material_section += f"""

----------------------------------------
MATERIAL TOTAL SUMMARY
  Total Quantity  : {total_quantity}
  Total Taxable   : {total_taxable:,.2f}
  Total IGST      : {total_igst:,.2f}
  Grand Total     : {grand_total:,.2f}
----------------------------------------
"""

    return material_section.strip(), remaining_text.strip()



# ==============================
# Section 6 - Banking Details
# ==============================

def format_banking_details(text):
    """
    Extracts Banking Details dynamically.
    Separates Address and Account Type correctly.
    """

    bank_name = ""
    address = ""
    account_type = ""
    account_number = ""
    ifsc_code = ""

    start_keyword = "Bank Details"
    end_keyword = "Corporate Office"

    if start_keyword in text and end_keyword in text:
        start = text.index(start_keyword)
        end = text.index(end_keyword)

        block = text[start:end]
        remaining_text = text[:start] + text[end:]
    else:
        return "", text

    block = block.replace("Bank Details", "").strip()

    # Remove company name if present
    block = block.replace("Chartered Information Systems Pvt. Ltd.", "").strip()

    # ---------------- IFSC ----------------
    match = re.search(r"IFSC\s*:\s*([A-Z0-9]+)", block)
    if match:
        ifsc_code = match.group(1)

    # ---------------- ACCOUNT NUMBER ----------------
    match = re.search(r"A.?C\s*No\.?\s*([\d ]+)", block)
    if match:
        account_number = match.group(1).replace(" ", "")

    # ---------------- ACCOUNT TYPE ----------------
    match = re.search(r",\s*([A-Za-z]+)\s*,\s*A.?C\s*No", block)
    if match:
        account_type = match.group(1)

    # ---------------- BANK NAME ----------------
    parts = block.split(",")
    if len(parts) > 0:
        bank_name = parts[0].strip()

    # ---------------- ADDRESS ----------------
    # Address is everything between Bank Name and Account Type
    match = re.search(rf"{re.escape(bank_name)},\s*(.*?),\s*{account_type}", block)
    if match:
        address = match.group(1).strip()

    banking_section = f"""
==============================
SECTION 6: BANKING DETAILS
==============================

Bank Name      : {bank_name}
Address        : {address}
Account Type   : {account_type}
Account Number : {account_number}
IFSC Code      : {ifsc_code}
"""

    return banking_section.strip(), remaining_text.strip()


# ======================================================
# SECTION 7 - TOTAL AMOUNT
# ======================================================
def format_total_amount(text):
    """
    Extracts Total Summary values dynamically.
    """

    total_taxable = ""
    total_tax = ""
    gross_amount = ""
    bank_charges = ""
    rounded_off = ""
    net_amount = ""
    amount_in_words = ""

    # ----------- TOTAL TAXABLE -----------
    match = re.search(r"Total\s*Taxable\s*Value\s*([\d,]+\.\d+)", text)
    if match:
        total_taxable = match.group(1)

    # ----------- TOTAL TAX -----------
    match = re.search(r"Total\s*Tax\s*([\d,]+\.\d+)", text)
    if match:
        total_tax = match.group(1)

    # ----------- GROSS AMOUNT -----------
    match = re.search(r"Gross\s*Amount\s*([\d,]+\.\d+)", text)
    if match:
        gross_amount = match.group(1)

    # ----------- BANK CHARGES -----------
    match = re.search(r"Bank\s*Charges\s*([\d,]+\.\d+)", text)
    if match:
        bank_charges = match.group(1)

    # ----------- ROUNDED OFF -----------
    match = re.search(r"Rounded\s*Off\s*([\d,]+\.\d+)", text)
    if match:
        rounded_off = match.group(1)

    # ----------- NET AMOUNT -----------
    match = re.search(r"Net\s*Amount\s*([\d,]+\.\d+)", text)
    if match:
        net_amount = match.group(1)

    # ----------- AMOUNT IN WORDS -----------
    match = re.search(
        r"Total\s*Invoice\s*Value\s*In\s*Words\s*(.*?)\s*Bank\s*Charges",
        text,
        re.DOTALL,
    )
    if match:
        amount_in_words = match.group(1).replace("Rs.", "").strip()

    # ----------- REMOVE TOTAL BLOCK -----------
    if "Total Taxable Value" in text and "For Chartered Information Systems Pvt. Ltd." in text:
        start = text.index("Total Taxable Value")
        end = text.index("For Chartered Information Systems Pvt. Ltd.")
        text = text[:start] + text[end:]

    total_section = f"""
==============================
SECTION 7: TOTAL AMOUNT
==============================

Total Taxable Amount : {total_taxable}
Total Tax            : {total_tax}
Gross Amount         : {gross_amount}
Bank Charges         : {bank_charges}
Rounded Off          : {rounded_off}
Net Amount           : {net_amount}
Amount In Words      : {amount_in_words}
"""

    return total_section.strip(), text.strip()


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




# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    process_invoice()