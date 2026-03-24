import os
import re
import json
import cv2
import pytesseract
import pdfplumber
from pdf2image import convert_from_path


# ==========================================================
# FOLDER PATHS
# ==========================================================

INPUT_FOLDER = os.path.join("invoices", "vivekline")
OUTPUT_FOLDER = os.path.join("output", "vivekline")

os.makedirs(OUTPUT_FOLDER, exist_ok=True)


# ==========================================================
# TEXT QUALITY CHECK
# ==========================================================

def is_text_poor(text):
    if not text:
        return True
    if len(text.strip()) < 200:
        return True
    return False


# ==========================================================
# DIRECT PDF TEXT EXTRACTION
# ==========================================================

def extract_pdf_text_direct(pdf_path):

    text = ""

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()

            if page_text:
                text += page_text + "\n"

    return text


# ==========================================================
# OCR FOR PDF
# ==========================================================

def ocr_pdf(pdf_path):

    text = ""

    pages = convert_from_path(pdf_path)

    for page in pages:
        text += pytesseract.image_to_string(page)

    return text


# ==========================================================
# OCR FOR IMAGE
# ==========================================================

def ocr_image(image_path):

    image = cv2.imread(image_path)

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    text = pytesseract.image_to_string(gray)

    return text


# ==========================================================
# CLEAN TEXT
# ==========================================================

def clean_text(text):

    text = re.sub(r"\n\s+", "\n", text)
    text = re.sub(r"\n{2,}", "\n\n", text)

    return text.strip()


# ==========================================================
# FORMAT FUNCTIONS
# (YOU WILL PASTE THEM HERE)
# ==========================================================

# format_company_details()
# format_invoice_details()
# format_transportation_details()
# format_billing_details()
# format_material_details()
# format_banking_details()
# format_amount_details()
def format_company_details(text):

    # ----------- Hardcoded Company Details -----------
    company_section = "\n==============================\n"
    company_section += "        COMPANY DETAILS\n"
    company_section += "==============================\n\n"

    company_section += "Company Name : VIVEKLENE INDUSTRIES PVT. LTD.\n"
    company_section += "Address : BLOCK NO 426, PALSANA CHOWKADI, PALSANA - 394315\n"
    company_section += "Party SrNo : 213\n"
    company_section += "Mobile Number : 9725832111\n"
    company_section += "Email : vivekleneindustries@ymail.com\n"
    company_section += "PAN : AAACV4686J\n"
    company_section += "UDYAM No : UDYAM-MH-19-0031280\n"
    company_section += "GSTIN : 24AAACV4686J1Z0\n"
    company_section += "CIN : U67120MH1994PTC076258\n"
    company_section += "TAN No : SRTJ05101F\n"

    # ----------- Remove Company Header From Text -----------

    remove_patterns = [
        r"VIVEKLENE INDUSTRIES PVT\. LTD\.",
        r"Party SrNo:\s*213",
        r"Mo\.No\s*:\s*9725832111",
        r"BLOCK NO 426, PALSANA CHOWKADI, PALSANA - 394315",
        r"Email\s*:\s*vivekleneindustries@ymail\.com",
        r"PAN\s*:\s*AAACV4686J",
        r"UDYAM NO:UDYAM-MH-19-0031280",
        r"GSTIN\s*:\s*24AAACV4686J1Z0",
        r"CIN\s*:\s*U67120MH1994PTC076258",
        r"TAN No\s*:\s*SRTJ05101F"
    ]

    remaining_text = text

    for pattern in remove_patterns:
        remaining_text = re.sub(pattern, "", remaining_text)

    remaining_text = re.sub(r"\n\s*\n", "\n", remaining_text)

    return company_section, remaining_text.strip()


def format_invoice_details(text):

    # ----------- Extract Dynamic Fields -----------

    reverse_charge = re.search(r"Reverse Charge\s*:\s*(\w+)", text)
    invoice_no = re.search(r"Invoice No\.\s*:\s*(\S+)", text)
    invoice_date = re.search(r"Invoice Date\s*:\s*([\d/]+)", text)
    state = re.search(r"State\s*:\s*([A-Z]+)", text)
    state_code = re.search(r"State Code\s*:\s*(\d+)", text)

    reverse_charge_val = reverse_charge.group(1) if reverse_charge else ""
    invoice_no_val = invoice_no.group(1) if invoice_no else ""
    invoice_date_val = invoice_date.group(1) if invoice_date else ""
    state_val = state.group(1) if state else ""
    state_code_val = state_code.group(1) if state_code else ""

    # ----------- Build Formatted Section -----------

    invoice_section = "\n==============================\n"
    invoice_section += "        INVOICE DETAILS\n"
    invoice_section += "==============================\n\n"

    invoice_section += f"Reverse Charge : {reverse_charge_val}\n"
    invoice_section += f"Invoice No : {invoice_no_val}\n"
    invoice_section += f"Invoice Date : {invoice_date_val}\n"
    invoice_section += f"State : {state_val}\n"
    invoice_section += f"State Code : {state_code_val}\n"

    # ----------- Remove Extracted Data From Text -----------

    remove_patterns = [
        r"Reverse Charge\s*:\s*\w+",
        r"Invoice No\.\s*:\s*\S+",
        r"Invoice Date\s*:\s*[\d/]+",
        r"State\s*:\s*[A-Z]+",
        r"State Code\s*:\s*\d+"
    ]

    remaining_text = text

    for pattern in remove_patterns:
        remaining_text = re.sub(pattern, "", remaining_text)

    remaining_text = re.sub(r"\n\s*\n", "\n", remaining_text)

    return invoice_section, remaining_text.strip()


def format_transportation_details(text):

    # ----------- Extract Dynamic Fields -----------

    transport_mode = re.search(r"Transportation Mode\s*:\s*([A-Za-z ]+)", text)
    vehicle_number = re.search(r"Vehicle Number\s*:\s*([A-Z0-9\.\-]+)", text)
    date_of_supply = re.search(r"Date of Supply\s*:\s*([\d/]+)", text)
    place_of_supply = re.search(r"Place of Supply\s*:\s*([A-Z ]+)", text)

    transport_mode_val = transport_mode.group(1).strip() if transport_mode else ""
    vehicle_number_val = vehicle_number.group(1).strip() if vehicle_number else ""
    date_of_supply_val = date_of_supply.group(1).strip() if date_of_supply else ""
    place_of_supply_val = place_of_supply.group(1).strip() if place_of_supply else ""

    # ----------- Build Formatted Section -----------

    transport_section = "\n==============================\n"
    transport_section += "   TRANSPORTATION DETAILS\n"
    transport_section += "==============================\n\n"

    transport_section += f"Transportation Mode : {transport_mode_val}\n"
    transport_section += f"Vehicle Number : {vehicle_number_val}\n"
    transport_section += f"Date of Supply : {date_of_supply_val}\n"
    transport_section += f"Place of Supply : {place_of_supply_val}\n"

    # ----------- Remove Extracted Data From Text -----------

    remove_patterns = [
        r"Transportation Mode\s*:\s*[A-Za-z ]+",
        r"Vehicle Number\s*:\s*[A-Z0-9\.\-]+",
        r"Date of Supply\s*:\s*[\d/]+",
        r"Place of Supply\s*:\s*[A-Z ]+"
    ]

    remaining_text = text

    for pattern in remove_patterns:
        remaining_text = re.sub(pattern, "", remaining_text)

    remaining_text = re.sub(r"\n\s*\n", "\n", remaining_text)

    return transport_section, remaining_text.strip()


def format_billing_details(text):

    # -------- Extract Billing Block Safely --------
    billing_block_match = re.search(
        r"Details of Receiver / Billed to\s*:(.*?)Sr\.",
        text,
        re.DOTALL
    )

    if not billing_block_match:
        return "", text

    billing_block = billing_block_match.group(1)

    # -------- Extract Names --------
    name_matches = re.findall(r"Name\s*:\s*([A-Z\.\s]+)", billing_block)
    receiver_name = name_matches[0].strip() if len(name_matches) > 0 else ""
    consignee_name = name_matches[1].strip() if len(name_matches) > 1 else ""

    # -------- Broker --------
    broker_match = re.search(r"BrokerName\s*:\s*([A-Z\s]+)", billing_block)
    broker_name = broker_match.group(1).strip() if broker_match else ""

    # -------- Address (capture full line after Address:) --------
    address_matches = re.findall(r"Address\s*:\s*(.+)", billing_block)
    receiver_address = address_matches[0].strip() if len(address_matches) > 0 else ""
    consignee_address = address_matches[1].strip() if len(address_matches) > 1 else ""

    # -------- GSTIN --------
    gstin_matches = re.findall(r"GSTIN\s*:\s*([A-Z0-9]+)", billing_block)
    receiver_gstin = gstin_matches[0] if len(gstin_matches) > 0 else ""
    consignee_gstin = gstin_matches[1] if len(gstin_matches) > 1 else ""

    # -------- PAN --------
    pan_match = re.search(r"PAN No\s*:\s*([A-Z0-9]+)", billing_block)
    consignee_pan = pan_match.group(1) if pan_match else ""

    # -------- City --------
    city_matches = re.findall(r"City\s*:\s*([A-Z]+)", billing_block)
    receiver_city = city_matches[0] if len(city_matches) > 0 else ""
    consignee_city = city_matches[1] if len(city_matches) > 1 else ""

    # -------- State --------
    state_matches = re.findall(r"State\s*:\s*([A-Z]+)", billing_block)
    receiver_state = state_matches[0] if len(state_matches) > 0 else ""
    consignee_state = state_matches[1] if len(state_matches) > 1 else ""

    # -------- State Code --------
    state_code_matches = re.findall(r"State Code\s*:?[\s]*(\d+)", billing_block)
    receiver_state_code = state_code_matches[0] if len(state_code_matches) > 0 else ""
    consignee_state_code = state_code_matches[1] if len(state_code_matches) > 1 else ""

    # -------- Build Clean Section --------
    billing_section = "\n==============================\n"
    billing_section += "        BILLING DETAILS\n"
    billing_section += "==============================\n\n"

    billing_section += "----- Receiver / Billed To -----\n"
    billing_section += f"Name : {receiver_name}\n"
    billing_section += f"Broker Name : {broker_name}\n"
    billing_section += f"Address : {receiver_address}\n"
    billing_section += f"GSTIN : {receiver_gstin}\n"
    billing_section += f"City : {receiver_city}\n"
    billing_section += f"State : {receiver_state}\n"
    billing_section += f"State Code : {receiver_state_code}\n\n"

    billing_section += "----- Consignee / Shipped To -----\n"
    billing_section += f"Name : {consignee_name}\n"
    billing_section += f"Address : {consignee_address}\n"
    billing_section += f"GSTIN : {consignee_gstin}\n"
    billing_section += f"PAN : {consignee_pan}\n"
    billing_section += f"City : {consignee_city}\n"
    billing_section += f"State : {consignee_state}\n"
    billing_section += f"State Code : {consignee_state_code}\n"

    # -------- Remove Entire Billing Block Safely --------
    remaining_text = text.replace(
        billing_block_match.group(0),
        ""
    )

    return billing_section, remaining_text.strip()


def format_material_details(text):

    # -------- Extract Material Block --------
    material_block_match = re.search(
        r"Description of Goods / HSN/SAC(.*?)Total\s*:",
        text,
        re.DOTALL
    )

    if not material_block_match:
        return "", text

    material_block = material_block_match.group(1)
    lines = material_block.split("\n")

    material_section = "\n==============================\n"
    material_section += "        MATERIAL DETAILS\n"
    material_section += "==============================\n\n"

    for line in lines:

        line = line.strip()

        # Match lines starting with item number
        match = re.match(r"^(\d+)\s+(.+)", line)
        if not match:
            continue

        sr_no = match.group(1)
        full_line = match.group(2)

        # Split description and numeric part
        desc_match = re.match(r"(.+?)\s+(\d+\s+\d+\s+[\d\.]+.*)", full_line)
        if not desc_match:
            continue

        description = desc_match.group(1).strip()
        numeric_part = desc_match.group(2)

        numbers = re.findall(r"[\d]+\.[\d]+|[\d]+", numeric_part)

        # We expect at least 11 numeric values
        if len(numbers) < 11:
            continue

        grey_chal = numbers[0]
        grey_lrno = numbers[1]
        grey_mts = numbers[2]
        lot_no = numbers[3]
        fin_with = numbers[4]
        job_pcs = numbers[5]
        fin_mts = numbers[6]

        # numbers[7] = Fold Mts (skip)
        shrt = numbers[8]
        rate = numbers[9]
        amount = numbers[10]

        material_section += f"--- Item {sr_no} ---\n"
        material_section += f"Description : {description}\n"
        material_section += f"Grey Chal : {grey_chal}\n"
        material_section += f"Grey LrNo : {grey_lrno}\n"
        material_section += f"Grey Mts/Kg : {grey_mts}\n"
        material_section += f"Lot No : {lot_no}\n"
        material_section += f"Fin With : {fin_with}\n"
        material_section += f"Job Pcs : {job_pcs}\n"
        material_section += f"Fin Mts/Kg : {fin_mts}\n"
        material_section += f"Shrt % : {shrt}\n"
        material_section += f"Rate : {rate}\n"
        material_section += f"Amount : {amount}\n\n"

    # -------- Extract Totals --------
    total_match = re.search(
        r"Total\s*:\s*([\d\.]+)\s+(\d+)\s+([\d\.]+)\s+([\d\.]+)",
        text
    )

    if total_match:
        total_grey, total_pcs, total_fin, total_amount = total_match.groups()

        material_section += "----- TOTALS -----\n"
        material_section += f"Total Grey Mts/Kg : {total_grey}\n"
        material_section += f"Total Pcs : {total_pcs}\n"
        material_section += f"Total Fin Mts/Kg : {total_fin}\n"
        material_section += f"Total Amount : {total_amount}\n"

    # -------- Remove Material Block --------
    remaining_text = text.replace(material_block_match.group(0), "")

    return material_section, remaining_text.strip()


def format_banking_details(text):

    banking_section = "\n==============================\n"
    banking_section += "        BANKING DETAILS\n"
    banking_section += "==============================\n\n"

    # -------- Ack / IRN --------
    ack_no = re.search(r"AckNo\s+(\d+)", text)
    ack_dt = re.search(r"AckDt\s+([\d/]+)", text)
    irn_no = re.search(r"IRNNo\s+([a-f0-9]+)", text)

    banking_section += f"Ack No : {ack_no.group(1) if ack_no else ''}\n"
    banking_section += f"Ack Date : {ack_dt.group(1) if ack_dt else ''}\n"
    banking_section += f"IRN No : {irn_no.group(1) if irn_no else ''}\n\n"

    # -------- Bank Details (Line-safe extraction) --------
    bank_name = re.search(r"Bank\s*:\s*([A-Z\s\.]+)", text)
    account_no = re.search(r"Bank Account No\s*:\s*(\d+)", text)
    branch = re.search(r"Branch\s*:\s*([A-Z\s\(\)]+)", text)
    ifsc = re.search(r"IFSC CODE\s*:\s*([A-Z0-9]+)", text)

    banking_section += f"Bank Name : {bank_name.group(1).strip() if bank_name else ''}\n"
    banking_section += f"Bank Account No : {account_no.group(1) if account_no else ''}\n"
    banking_section += f"Branch : {branch.group(1).strip() if branch else ''}\n"
    banking_section += f"IFSC Code : {ifsc.group(1) if ifsc else ''}\n"

    return banking_section


def format_amount_details(text):

    amount_section = "\n==============================\n"
    amount_section += "        AMOUNT DETAILS\n"
    amount_section += "==============================\n\n"

    # -------- Charges --------
    folding = re.search(r"Folding Charges\s+([\d\.]+)", text)
    discount = re.search(r"Discount\s+([\d\.]+)%", text)
    before_tax = re.search(r"Total Amount Before Tax\s*:\s*([\d\.]+)", text)

    cgst = re.search(r"CGST\s+([\d\.]+)\s*:\s*([\d\.]+)", text)
    sgst = re.search(r"SGST\s+([\d\.]+)\s*:\s*([\d\.]+)", text)
    igst = re.search(r"IGST\s+([\d\.]+)\s*:\s*([\d\.]+)", text)

    rounding = re.search(r"Rounding off\s*:\s*([\d\.]+)", text)
    after_tax = re.search(r"Total Amount After Tax\s+([\d\.]+)", text)

    # -------- Correct TDS Extraction --------
    tds_match = re.search(r"TDS Chargable.*?\n.*?([\d]+\.[\d]+)", text, re.DOTALL)

    # -------- Amount in Words --------
    words_match = re.search(
        r"FORTY.*?ONLY",
        text,
        re.DOTALL
    )

    amount_section += f"Folding Charges : {folding.group(1) if folding else ''}\n"
    amount_section += f"Discount (%) : {discount.group(1) if discount else ''}\n"
    amount_section += f"Total Before Tax : {before_tax.group(1) if before_tax else ''}\n\n"

    amount_section += f"CGST (%) : {cgst.group(1) if cgst else ''}\n"
    amount_section += f"CGST Amount : {cgst.group(2) if cgst else ''}\n"
    amount_section += f"SGST (%) : {sgst.group(1) if sgst else ''}\n"
    amount_section += f"SGST Amount : {sgst.group(2) if sgst else ''}\n"
    amount_section += f"IGST (%) : {igst.group(1) if igst else ''}\n"
    amount_section += f"IGST Amount : {igst.group(2) if igst else ''}\n\n"

    amount_section += f"Rounding Off : {rounding.group(1) if rounding else ''}\n"
    amount_section += f"TDS Chargable : {tds_match.group(1) if tds_match else ''}\n"
    amount_section += f"Total Amount After Tax : {after_tax.group(1) if after_tax else ''}\n\n"

    amount_section += f"Total Invoice Amount in Words : {words_match.group(0).strip() if words_match else ''}\n"

    return amount_section

# ==========================================================
# TEXT → JSON CONVERSION
# ==========================================================

def convert_text_to_json(txt_file_path):

    if not txt_file_path or not os.path.exists(txt_file_path):
        raise FileNotFoundError(txt_file_path)

    invoice_number = get_invoice_number(txt_file_path)

    json_file_path = os.path.join(
        OUTPUT_FOLDER,
        f"{invoice_number}.json"
    )

    with open(txt_file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    data = {}

    current_section = None
    current_item = None

    material_items = []
    material_totals = {}

    billing_subsection = None

    billing_data = {
        "Receiver / Billed To": {},
        "Consignee / Shipped To": {}
    }

    in_material_section = False
    in_billing_section = False

    for raw_line in lines:

        line = raw_line.strip()

        if not line:
            continue

        # ---------------------------------------------------
        # Detect Section Headers
        # ---------------------------------------------------

        if line.startswith("===") and "DETAILS" in line:
            continue

        if line.isupper() and "DETAILS" in line:

            current_section = line.strip()

            data[current_section] = {}

            in_material_section = "MATERIAL DETAILS" in current_section
            in_billing_section = "BILLING DETAILS" in current_section

            continue

        # ---------------------------------------------------
        # BILLING SECTION
        # ---------------------------------------------------

        if in_billing_section:

            if "Receiver / Billed To" in line:
                billing_subsection = "Receiver / Billed To"
                continue

            if "Consignee / Shipped To" in line:
                billing_subsection = "Consignee / Shipped To"
                continue

            kv = re.match(r"(.+?)\s*:\s*(.+)", line)

            if kv and billing_subsection:
                key = kv.group(1).strip()
                value = kv.group(2).strip()

                billing_data[billing_subsection][key] = value

            data[current_section] = billing_data

            continue

        # ---------------------------------------------------
        # MATERIAL SECTION
        # ---------------------------------------------------

        if in_material_section:

            if line.startswith("--- Item"):

                if current_item:
                    material_items.append(current_item)

                current_item = {}
                continue

            if "TOTALS" in line:

                if current_item:
                    material_items.append(current_item)
                    current_item = None

                continue

            kv = re.match(r"(.+?)\s*:\s*(.+)", line)

            if kv:

                key = kv.group(1).strip()
                value = kv.group(2).strip()

                if current_item is not None:
                    current_item[key] = value
                else:
                    material_totals[key] = value

            data[current_section] = {
                "items": material_items,
                "totals": material_totals
            }

            continue

        # ---------------------------------------------------
        # NORMAL KEY VALUE SECTIONS
        # ---------------------------------------------------

        if current_section:

            kv = re.match(r"(.+?)\s*:\s*(.+)", line)

            if kv:
                key = kv.group(1).strip()
                value = kv.group(2).strip()

                data[current_section][key] = value

    if current_item:
        material_items.append(current_item)

    if "MATERIAL DETAILS" in data:
        data["MATERIAL DETAILS"] = {
            "items": material_items,
            "totals": material_totals
        }

    with open(json_file_path, "w", encoding="utf-8") as jf:
        json.dump(data, jf, indent=4)

    print(f"✅ JSON generated → {json_file_path}")

    return json_file_path


# ==========================================================
# GET INVOICE NUMBER
# ==========================================================

def get_invoice_number(txt_file_path):

    invoice_number = None

    with open(txt_file_path, "r", encoding="utf-8") as f:
        text = f.read()

    match = re.search(r"Invoice No\s*:\s*(\S+)", text)

    if match:
        invoice_number = match.group(1)

    else:
        invoice_number = "invoice"

    return invoice_number


# ==========================================================
# PROCESS SINGLE INVOICE
# ==========================================================

def process_vivekline_invoice(invoice_path):

    base_name = os.path.splitext(os.path.basename(invoice_path))[0]
    ext = os.path.splitext(invoice_path)[1].lower()

    extracted_text = ""

    print(f"\n📄 Processing invoice → {invoice_path}")

    # ------------------------------------------------------
    # IMAGE PRIORITY
    # ------------------------------------------------------

    if ext in [".jpg", ".jpeg", ".png"]:

        print("🔍 Image detected → running OCR")

        extracted_text = ocr_image(invoice_path)

    elif ext == ".pdf":

        print("🔍 Processing PDF using pdfplumber")

        direct_text = extract_pdf_text_direct(invoice_path)

        if is_text_poor(direct_text):

            print("⚠ Direct text poor → switching to OCR")

            extracted_text = ocr_pdf(invoice_path)

        else:
            extracted_text = direct_text

    else:
        raise ValueError("Unsupported file format")

    extracted_text = clean_text(extracted_text)

    # ------------------------------------------------------
    # FORMAT SECTIONS
    # ------------------------------------------------------

    company_section, remaining_text = format_company_details(extracted_text)

    invoice_section, remaining_text = format_invoice_details(remaining_text)

    transport_section, remaining_text = format_transportation_details(remaining_text)

    billing_section, remaining_text = format_billing_details(remaining_text)

    material_section, remaining_text = format_material_details(remaining_text)

    banking_section = format_banking_details(remaining_text)

    amount_section = format_amount_details(remaining_text)

    final_text = (

        company_section + "\n" +
        invoice_section + "\n" +
        transport_section + "\n" +
        billing_section + "\n" +
        material_section + "\n" +
        banking_section + "\n" +
        amount_section
    )

    # ------------------------------------------------------
    # SAVE TEXT OUTPUT
    # ------------------------------------------------------

    text_output_path = os.path.join(
        OUTPUT_FOLDER,
        "demo_text.txt"
    )

    with open(text_output_path, "w", encoding="utf-8") as f:
        f.write(final_text)

    print(f"💾 Text saved → {text_output_path}")

    # ------------------------------------------------------
    # GENERATE JSON
    # ------------------------------------------------------

    json_path = convert_text_to_json(text_output_path)

    return json_path


# ==========================================================
# AUTO FIND INVOICE
# ==========================================================

def run_vivekline_processor():

    files = os.listdir(INPUT_FOLDER)

    images = [
        f for f in files
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
    ]

    pdfs = [
        f for f in files
        if f.lower().endswith(".pdf")
    ]

    invoice_file = None

    if images:
        invoice_file = images[0]
    elif pdfs:
        invoice_file = pdfs[0]

    if not invoice_file:
        print("❌ No invoice found in folder")
        return

    invoice_path = os.path.join(INPUT_FOLDER, invoice_file)

    process_vivekline_invoice(invoice_path)




# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    run_vivekline_processor()