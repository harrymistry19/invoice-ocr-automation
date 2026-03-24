import os
import cv2
import pytesseract
from pdf2image import convert_from_path
import numpy as np
import re
import json

# ---------------------------------------------------------
# CONFIG
# ---------------------------------------------------------

IMAGE_EXTENSIONS = [".jpg", ".jpeg", ".png"]
PDF_EXTENSIONS = [".pdf"]

INPUT_DIR = os.path.join("invoices", "technocore")
OUTPUT_DIR = os.path.join("output", "technocore")

# ---------------------------------------------------------
# FIND FILE (IMAGE PRIORITY)
# ---------------------------------------------------------

def get_invoice_file():

    if not os.path.exists(INPUT_DIR):
        print("[ERROR] technocore folder not found")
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
        print("[ERROR] Cannot read image")
        return ""

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)[1]

    text = pytesseract.image_to_string(gray, config="--oem 3 --psm 6")

    return text


# ---------------------------------------------------------
# OCR PDF
# ---------------------------------------------------------

def ocr_pdf(path):

    pages = convert_from_path(path, dpi=300)

    full_text = ""

    for page in pages:
        page_np = np.array(page)
        gray = cv2.cvtColor(page_np, cv2.COLOR_BGR2GRAY)
        gray = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)[1]

        text = pytesseract.image_to_string(gray, config="--oem 3 --psm 6")
        full_text += text + "\n"

    return full_text


# ---------------------------------------------------------
# SECTION 1 – COMPANY DETAILS
# ---------------------------------------------------------

def format_company_details(ocr_text):

    lines = []

    lines.append("COMPANY DETAILS")
    lines.append("Company Name : TECHNO CORE LOGIC LIMITED LIABILITY PARTNERSHIP")
    lines.append("Address      : 104, The Pentagon, Shahu College Road,")
    lines.append("               Parvati Industrial Estate Behind Kaka Halwai,")
    lines.append("               Swargate, PUNE, Maharashtra 411009, India")
    lines.append("GSTIN        : 27AAQFT6069C1ZS")
    lines.append("")

    formatted_section = "\n".join(lines)

    return formatted_section, ocr_text


# ---------------------------------------------------------
# SECTION 2 – INVOICE DETAILS
# ---------------------------------------------------------

def format_invoice_details(ocr_text):

    invoice_number = ""
    invoice_date = ""
    due_date = ""

    cleaned_text = ocr_text

    # Invoice Number
    match_inv = re.search(
        r"Invoice\s*Number\s*[:\-]?\s*([A-Z0-9\-]+)",
        ocr_text,
        re.IGNORECASE
    )
    if match_inv:
        invoice_number = match_inv.group(1).strip()
        cleaned_text = cleaned_text.replace(match_inv.group(0), "")

    # Invoice Date
    match_date = re.search(
        r"Invoice\s*Date\s*[:\-]?\s*([0-9]{1,3}\s*[A-Za-z]{3}\s*[0-9]{4})",
        ocr_text,
        re.IGNORECASE
    )
    if match_date:
        invoice_date = match_date.group(1).strip().replace("228", "28")
        cleaned_text = cleaned_text.replace(match_date.group(0), "")

    # Due Date
    match_due = re.search(
        r"Due\s*Date\s*[:\-]?\s*([0-9]{1,3}\s*[A-Za-z]{3}\s*[0-9]{4})",
        ocr_text,
        re.IGNORECASE
    )
    if match_due:
        due_date = match_due.group(1).strip().replace("228", "28")
        cleaned_text = cleaned_text.replace(match_due.group(0), "")

    formatted_section = (
        "INVOICE DETAILS\n"
        f"Invoice Number : {invoice_number}\n"
        f"Invoice Date   : {invoice_date}\n"
        f"Due Date       : {due_date}\n\n"
    )

    return formatted_section, cleaned_text


# ---------------------------------------------------------
# SECTION 3 – TRANSPORTATION DETAILS
# ---------------------------------------------------------

def format_transportation_details(ocr_text):

    place = ""
    code = ""
    sales_person = ""

    cleaned_text = ocr_text

    # Place Of Supply
    match_place = re.search(
        r"Place\s*Of\s*Supply\s*[:\-]?\s*([A-Za-z\s]+)\s*\(?(\d{2})\)?",
        ocr_text,
        re.IGNORECASE
    )
    if match_place:
        place = match_place.group(1).strip()
        code = match_place.group(2).strip()
        cleaned_text = cleaned_text.replace(match_place.group(0), "")

    # Sales Person
    match_sales = re.search(
        r"Sales\s*Person\s*/?\s*Referred\s*By\s*[:\-]?\s*([A-Za-z\s]+)",
        ocr_text,
        re.IGNORECASE
    )
    if match_sales:
        sales_person = match_sales.group(1).strip()
        cleaned_text = cleaned_text.replace(match_sales.group(0), "")

    formatted_section = (
        "TRANSPORTATION DETAILS\n"
        f"Place of Supply : {place}\n"
        f"Code            : {code}\n"
        f"Sales Person    : {sales_person}\n\n"
    )

    return formatted_section, cleaned_text


# ---------------------------------------------------------
# BILLING DETAILS
# ---------------------------------------------------------

def format_billing_details(ocr_text):

    # Hardcoded billing details
    formatted_section = (
        "BILLING DETAILS\n"
        "Customer Name : GALAXYERP SOFTWARE SOLUTION\n"
        "Address       : C-303, YAGNIK RESIDENCY, L.P. SAVANI ROAD, ADAJAN\n"
        "City          : SURAT\n"
        "Pincode       : 395009\n"
        "State         : Gujarat\n"
        "GSTIN         : 24BCWPS9308C1Z7\n\n"
    )

    cleaned_text = ocr_text

    # 🔥 Remove full Bill To block safely
    cleaned_text = re.sub(
        r"Bill\s*To\s*Ship\s*To.*?(?=\n#)",
        "",
        cleaned_text,
        flags=re.IGNORECASE | re.DOTALL
    )

    return formatted_section, cleaned_text


# ---------------------------------------------------------
# MATERIAL DETAILS
# ---------------------------------------------------------

def format_material_details(ocr_text):

    material_lines = []
    cleaned_text = ocr_text

    lines = ocr_text.split("\n")

    start_index = None
    end_index = None

    # Find start of item table
    for i, line in enumerate(lines):
        if "HSN/SAC" in line and "Qty" in line:
            start_index = i
            break

    # Find end of item section (before "Items in Total")
    for i, line in enumerate(lines):
        if "Items in Total" in line:
            end_index = i
            break

    if start_index is None or end_index is None:
        return "MATERIAL DETAILS\n\n", ocr_text

    table_lines = lines[start_index + 1:end_index]

    materials = []

    for line in table_lines:
        line = line.strip()

        # Match lines starting with serial number
        match_item = re.match(
            r"(\d+)\s+(.+?)\s+(\d{6})\s+([\d,]+\.\d+)\s+([\d\.]+)\s+([\d,]+\.\d+)",
            line
        )

        if match_item:
            sr_no = match_item.group(1)
            description = match_item.group(2)
            hsn = match_item.group(3)
            qty = match_item.group(4)
            rate = match_item.group(5)
            amount = match_item.group(6)

            materials.append({
                "sr_no": sr_no,
                "description": description,
                "hsn": hsn,
                "qty": qty,
                "rate": rate,
                "amount": amount
            })

    # Format output
    formatted_section = "MATERIAL DETAILS\n"

    for item in materials:
        formatted_section += (
            f"Sr No.        : {item['sr_no']}\n"
            f"Description   : {item['description']}\n"
            f"HSN/SAC       : {item['hsn']}\n"
            f"Quantity      : {item['qty']}\n"
            f"Rate          : {item['rate']}\n"
            f"Amount        : {item['amount']}\n"
            f"{'-'*40}\n"
        )

    formatted_section += "\n"

    # Remove raw table from text
    block_text = "\n".join(lines[start_index:end_index])
    cleaned_text = cleaned_text.replace(block_text, "")

    return formatted_section, cleaned_text


# ---------------------------------------------------------
# BANKING DETAILS
# ---------------------------------------------------------

def format_banking_details(ocr_text):

    bank_name = ""
    branch = ""
    account_no = ""
    ifsc = ""
    upi = ""

    cleaned_text = ocr_text

    # BANK line
    match_bank = re.search(r"BANK\s*:\s*(.+)", ocr_text, re.IGNORECASE)
    if match_bank:
        bank_full = match_bank.group(1).strip().rstrip(",")
        # Split bank and branch if comma present
        if "," in bank_full:
            parts = bank_full.split(",", 1)
            bank_name = parts[0].strip()
            branch = parts[1].strip()
        else:
            bank_name = bank_full
        cleaned_text = cleaned_text.replace(match_bank.group(0), "")

    # Account number (digits only)
    match_acc = re.search(r"A/C\s*NO\.?\s*:\s*([0-9]+)", ocr_text, re.IGNORECASE)
    if match_acc:
        account_no = match_acc.group(1).strip()
        cleaned_text = cleaned_text.replace(match_acc.group(0), "")

    # IFSC code (4 letters + 0 + 6 digits)
    match_ifsc = re.search(r"\b[A-Z]{4}0[0-9]{6}\b", ocr_text)
    if match_ifsc:
        ifsc = match_ifsc.group(0).strip()
        cleaned_text = cleaned_text.replace(match_ifsc.group(0), "")

    # UPI ID
    match_upi = re.search(r"[a-zA-Z0-9.\-_]+@[a-zA-Z]+", ocr_text)
    if match_upi:
        upi = match_upi.group(0).strip()
        cleaned_text = cleaned_text.replace(match_upi.group(0), "")

    formatted_section = (
        "BANKING DETAILS\n"
        f"Bank Name      : {bank_name}\n"
        f"Branch         : {branch}\n"
        f"Account Number : {account_no}\n"
        f"IFSC Code      : {ifsc}\n"
        f"UPI ID         : {upi}\n\n"
    )

    return formatted_section, cleaned_text


# ---------------------------------------------------------
# AMOUNT DETAILS
# ---------------------------------------------------------

def format_amount_details(ocr_text):

    subtotal = ""
    taxable_amount = ""
    igst = ""
    cgst = ""
    sgst = ""
    total_amount = ""
    balance_due = ""
    amount_words = ""

    # Sub Total
    match_sub = re.search(r"Sub\s*Total\s+([\d,]+\.\d+)", ocr_text, re.IGNORECASE)
    if match_sub:
        subtotal = match_sub.group(1)

    # Total Taxable Amount
    match_taxable = re.search(r"Total\s*Taxable\s*Amount\s+([\d,]+\.\d+)", ocr_text, re.IGNORECASE)
    if match_taxable:
        taxable_amount = match_taxable.group(1)

    # IGST
    match_igst = re.search(r"IGST.*?([\d,]+\.\d+)", ocr_text, re.IGNORECASE)
    if match_igst:
        igst = match_igst.group(1)

    # CGST
    match_cgst = re.search(r"CGST.*?([\d,]+\.\d+)", ocr_text, re.IGNORECASE)
    if match_cgst:
        cgst = match_cgst.group(1)

    # SGST
    match_sgst = re.search(r"SGST.*?([\d,]+\.\d+)", ocr_text, re.IGNORECASE)
    if match_sgst:
        sgst = match_sgst.group(1)

    # 🔥 FIXED TOTAL AMOUNT
    # Match line starting with Total and ending with amount
    match_total = re.search(r"\nTotal\s+([\d,]+\.\d+)", ocr_text)
    if match_total:
        total_amount = match_total.group(1)

    # Balance Due
    match_balance = re.search(r"Balance\s*Due\s+([\d,]+\.\d+)", ocr_text, re.IGNORECASE)
    if match_balance:
        balance_due = match_balance.group(1)

    # Amount in Words
    match_words = re.search(r"Indian\s*Rupee\s+(.+?)Only", ocr_text, re.IGNORECASE)
    if match_words:
        amount_words = "Indian Rupee " + match_words.group(1).strip() + " Only"

    formatted_section = (
        "AMOUNT DETAILS\n"
        f"Sub Total            : {subtotal}\n"
        f"Total Taxable Amount : {taxable_amount}\n"
        f"IGST                 : {igst}\n"
        f"CGST                 : {cgst}\n"
        f"SGST                 : {sgst}\n"
        f"Total Amount         : {total_amount}\n"
        f"Balance Due          : {balance_due}\n"
        f"Amount in Words      : {amount_words}\n\n"
    )

    # 🔥 REMOVE EVERYTHING AFTER AMOUNT SECTION
    cleaned_text = ""

    return formatted_section, cleaned_text


# ---------------------------------------------------------
# EXTRACT TEXT PIPELINE
# ---------------------------------------------------------

def run_extract_text(invoice_path):

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    ext = os.path.splitext(invoice_path)[1].lower()

    print(f"[INFO] Processing Technocore Invoice → {invoice_path}")

    if ext in IMAGE_EXTENSIONS:
        ocr_text = ocr_image(invoice_path)
    elif ext in PDF_EXTENSIONS:
        ocr_text = ocr_pdf(invoice_path)
    else:
        return None

    company_section, remaining_text = format_company_details(ocr_text)
    invoice_section, remaining_text = format_invoice_details(remaining_text)
    transport_section, remaining_text = format_transportation_details(remaining_text)
    billing_section, remaining_text = format_billing_details(remaining_text)
    material_section, remaining_text = format_material_details(remaining_text)
    banking_section, remaining_text = format_banking_details(remaining_text)
    amount_section, remaining_text = format_amount_details(remaining_text)

    final_text = (
        company_section + "\n" +
        invoice_section + "\n" +
        transport_section + "\n" +
        billing_section + "\n" +
        material_section + "\n" +
        banking_section + "\n" +
        amount_section
    )

    output_file = os.path.join(OUTPUT_DIR, "demo_text.txt")

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(final_text)

    print(f"[SUCCESS] OCR text saved → {output_file}")

    return output_file


# ---------------------------------------------------------
# TEXT → JSON CONVERSION
# ---------------------------------------------------------

def convert_text_to_json(txt_file_path):

    with open(txt_file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    data = {}
    current_section = None
    current_items = []
    current_item = None
    in_material_section = False
    invoice_number = "unknown_invoice"

    for line in lines:

        line = line.rstrip()

        if line.startswith("Invoice Number"):
            invoice_number = line.split(":")[1].strip()

        if line.isupper() and "DETAILS" in line:

            if current_section and current_items:
                data[current_section]["items"] = current_items

            current_section = line.strip()
            data[current_section] = {}
            current_items = []
            current_item = None
            in_material_section = "MATERIAL" in current_section
            continue

        if not current_section or not line.strip():
            continue

        if in_material_section:

            if line.startswith("Sr No."):
                if current_item:
                    current_items.append(current_item)
                current_item = {}

            kv = re.match(r"\s*(.+?)\s*:\s*(.+)", line)

            if kv:
                key = kv.group(1).strip().lower().replace(" ", "_").replace(".", "")
                value = kv.group(2).strip()

                if current_item is not None:
                    current_item[key] = value
                continue

            if line.startswith("-") and current_item:
                current_items.append(current_item)
                current_item = None

            continue

        kv = re.match(r"\s*(.+?)\s*:\s*(.+)", line)

        if kv:
            key = kv.group(1).strip().lower().replace(" ", "_").replace(".", "").replace("/", "_")
            value = kv.group(2).strip()
            data[current_section][key] = value

    if current_item:
        current_items.append(current_item)

    if current_section and current_items:
        data[current_section]["items"] = current_items

    json_path = os.path.join(OUTPUT_DIR, f"{invoice_number}.json")

    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump(data, jf, indent=4)

    print(f"[SUCCESS] JSON saved → {json_path}")

    return json_path


# ---------------------------------------------------------
# MAIN PROCESSOR
# ---------------------------------------------------------

def process_technocore():

    invoice_path = get_invoice_file()

    if not invoice_path:
        print("[ERROR] No invoice found")
        return

    txt_file = run_extract_text(invoice_path)

    if txt_file:
        convert_text_to_json(txt_file)



# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    process_technocore()