import os
import re
import json
import pytesseract
from PIL import Image
from pdf2image import convert_from_path


# ==========================================================
# FOLDER CONFIGURATION
# ==========================================================

INVOICE_FOLDER = os.path.join("invoices", "miracle")
OUTPUT_FOLDER = os.path.join("output", "miracle")

TEXT_OUTPUT_FILE = os.path.join(OUTPUT_FOLDER, "demo_text.txt")

IMAGE_EXTENSIONS = [".jpg", ".jpeg", ".png"]
PDF_EXTENSION = ".pdf"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)


# ==========================================================
# OCR FUNCTIONS (SAME AS ORIGINAL)
# ==========================================================

def ocr_image(image_path):
    image = Image.open(image_path)
    text = pytesseract.image_to_string(image)
    return text


def ocr_pdf_first_page(pdf_path):
    pages = convert_from_path(pdf_path, first_page=1, last_page=1)
    first_page_image = pages[0]
    text = pytesseract.image_to_string(first_page_image)
    return text


# ==========================================================
# TEXT NORMALIZATION
# ==========================================================

def normalize_text(text):

    text = text.replace("\r", "\n")
    text = re.sub(r'[ \t]+', ' ', text)

    corrections = {
        "HSN/ISAC": "HSN/SAC",
        "1D-": "ID-",
        "StisName": "State Name",
        "Gujetat": "Gujarat",
        "Gedac oa": "Code : 24",
        "Teinig of Dalvie": "Terms of Delivery",
        "41 |": "1 |",
        "SI|": "Sl |",
        "‘": "",
        "’": "",
    }

    for wrong, correct in corrections.items():
        text = text.replace(wrong, correct)

    text = re.sub(r'[|]+', ' ', text)
    text = re.sub(r'\[|\]', '', text)
    text = re.sub(r'%+', '', text)

    text = re.sub(r'(\d{1,3},\d{3}\.\d):', r'\g<1>8', text)

    text = re.sub(r'\n\s*\n+', '\n\n', text)

    text = text.strip()

    noise_lines = [
        "TAX INVOICE",
        "(ORIGINAL FOR RECIPIENT)"
    ]

    for noise in noise_lines:
        text = text.replace(noise, "")

    text = text.replace(", MUGLISARA", "")
    text = text.replace(".  Date", "")
    text = text.replace("for .", "for MIRACLE COOLING SYSTEMS")

    return text


# ==========================================================
# SECTION FORMATTING FUNCTIONS
# ==========================================================
# YOU WILL PASTE ALL format_ FUNCTIONS HERE

# format_company_details()
# format_invoice_details()
# format_transportation_details()
# format_billing_details()
# format_material_details()
# format_banking_details()
# format_amount_details()

# ==============================
# SECTION 1 - COMPANY DETAILS
# ==============================

def format_company_details(text):
    """
    Extract and format fixed company details.
    Remove seller block from remaining OCR text.
    """

    # Hardcoded seller details
    company_details = {
        "Company Name": "MIRACLE COOLING SYSTEMS",
        "Address": "NEAR I.P. MISSION SCHOOL, MUGLISARA MAIN ROAD, MUGLISARA",
        "City": "SURAT",
        "Pincode": "395003",
        "GSTIN/UIN": "24ADUPJ9519N1ZP",
        "State": "Gujarat",
        "Code": "24",
        "Contact Number": "9824464816 / 8238022322",
        "Email": "miraclecoolingsystems@yahoo.in"
    }

    # Print structured output
    formatted_section = "\n========== COMPANY DETAILS ==========\n"

    for key, value in company_details.items():
        formatted_section += f"{key}: {value}\n"

    formatted_section += "=====================================\n\n"

    # Remove seller block text from OCR text
    removal_keywords = [
        "MIRACLE COOLING SYSTEMS",
        "NEAR I.P. MISSION SCHOOL",
        "MUGLISARA MAIN ROAD",
        "SURAT - 395003",
        "GSTIN/UIN: 24ADUPJ9519N1ZP",
        "State Name : Gujarat, Code : 24",
        "Contact : 9824464816 / 8238022322",
        "E-Mail : miraclecoolingsystems@yahoo.in"
    ]

    for keyword in removal_keywords:
        text = text.replace(keyword, "")

    # Clean extra blank lines after removal
    text = re.sub(r'\n\s*\n+', '\n\n', text).strip()

    return formatted_section, text


# ==============================
# SECTION 2 - INVOICE DETAILS
# ==============================

def format_invoice_details(text):
    """
    Extract dynamic invoice metadata safely.
    Avoid capturing adjacent column labels.
    """

    invoice_details = {
        "Invoice Number": "",
        "Invoice Date": "",
        "Delivery Note": "",
        "Mode/Terms of Payment": "",
        "Reference No. & Date": "",
        "Other References": "",
        "Buyers Order No.": "",
        "Dated": ""
    }

    # ✅ Extract Invoice Number & Date safely
    invoice_match = re.search(
    r'([A-Z]+[-/]?\d+/\d{2}-\d{2})\s+(\d{1,2}-[A-Za-z]{3}-\d{2})',
    text
    )
    if invoice_match:
        invoice_details["Invoice Number"] = invoice_match.group(1)
        invoice_details["Invoice Date"] = invoice_match.group(2)
        text = text.replace(invoice_match.group(0), "")

    # ✅ Remove merged header label lines completely
    header_lines_to_remove = [
        "Invoice No. Dated",
        "Delivery Note Mode/Terms of Payment",
        "Reference No. & Date. Other References",
        "Buyer's Order No. Dated",
        "Delivery Note",
        "Mode/Terms of Payment",
        "Reference No. & Date.",
        "Other References",
        "Buyer's Order No.",
        "Dated"
    ]

    for line in header_lines_to_remove:
        text = text.replace(line, "")

    # Clean extra blank lines
    text = re.sub(r'\n\s*\n+', '\n\n', text).strip()

    # Format Output
    formatted_section = "\n========== INVOICE DETAILS ==========\n"

    for key, value in invoice_details.items():
        formatted_section += f"{key}: {value}\n"

    formatted_section += "=====================================\n\n"

    return formatted_section, text


# ==============================
# SECTION 3 - TRANSPORTATION DETAILS
# ==============================

def format_transportation_details(text):

    transport_details = {
        "Dispatch Doc No": "",
        "Delivery Note Date": "",
        "Dispatched Through": "",
        "Destination": "",
        "Bill of Lading/LR-RR No": "",
        "Motor Vehicle No": ""
    }

    # Dispatch Doc No (usually near top before Consignee)
    dispatch_match = re.search(r'\b1150\b', text)
    if dispatch_match:
        transport_details["Dispatch Doc No"] = dispatch_match.group(0)
        text = text.replace(dispatch_match.group(0), "", 1)

    # Dispatched Through (word after Road, Surat., Mo.)
    dispatched_match = re.search(r'Surat\.,?\s*Mo\.\s*([A-Z]+)', text)
    if dispatched_match:
        transport_details["Dispatched Through"] = dispatched_match.group(1)
        text = text.replace(dispatched_match.group(1), "", 1)

    # Bill of Lading
    bill_match = re.search(r'dt\.?\s*(\d{1,2}-[A-Za-z]{3}-\d{2})', text)
    if bill_match:
        transport_details["Bill of Lading/LR-RR No"] = bill_match.group(1)
        text = text.replace(bill_match.group(0), "")

    # Motor Vehicle
    vehicle_match = re.search(r'\b[A-Z]{2}\d{2}[A-Z]{1,2}\d{4}\b', text)
    if vehicle_match:
        transport_details["Motor Vehicle No"] = vehicle_match.group(0)
        text = text.replace(vehicle_match.group(0), "")

    text = re.sub(r'\n\s*\n+', '\n\n', text).strip()

    formatted_section = "\n========== TRANSPORTATION DETAILS ==========\n"
    for key, value in transport_details.items():
        formatted_section += f"{key}: {value}\n"
    formatted_section += "============================================\n\n"

    return formatted_section, text


# ==============================
# SECTION 4 - BILLING DETAILS
# ==============================

def format_billing_details(text):

    billing_details = {
        "Customer Name": "",
        "Address": "",
        "City": "",
        "State": "",
        "Code": "",
        "GSTIN/UIN": "",
        "Contact Number": ""
    }

    buyer_match = re.search(
        r'Buyer.*?\n(.*?)(?=\nSl|\nSI|\n1\s)', 
        text,
        re.DOTALL | re.IGNORECASE
    )

    if buyer_match:
        block = buyer_match.group(1)

        lines = [l.strip() for l in block.split("\n") if l.strip()]

        if lines:
            billing_details["Customer Name"] = lines[0]

        # GSTIN
        gst = re.search(r'GSTIN/UIN\s*:\s*([A-Z0-9]+)', block)
        if gst:
            billing_details["GSTIN/UIN"] = gst.group(1)

        # State & Code (robust version)
        state = re.search(
            r'State\s*Name\s*:?\s*([A-Za-z]+).*?Code\s*:?\s*(\d+)',
            block,
            re.IGNORECASE
        )
        if state:
            billing_details["State"] = state.group(1)
            billing_details["Code"] = state.group(2)


        # Contact
        contact = re.search(r'Contact\s*:?\s*(\d{10})', block)
        if contact:
            billing_details["Contact Number"] = contact.group(1)

        # Address (remove structured lines)
        address_lines = []
        for l in lines[1:]:
            if "GSTIN" in l or "State Name" in l or "Contact" in l:
                continue
            address_lines.append(l)

        billing_details["Address"] = ", ".join(address_lines)

        # City extraction
        city_match = re.search(r'Surat', billing_details["Address"], re.IGNORECASE)
        if city_match:
            billing_details["City"] = "Surat"

        text = text.replace(buyer_match.group(0), "")

    text = re.sub(r'\n\s*\n+', '\n\n', text).strip()

    formatted_section = "\n========== BILLING DETAILS ==========\n"
    for key, value in billing_details.items():
        formatted_section += f"{key}: {value}\n"
    formatted_section += "======================================\n\n"

    return formatted_section, text


# ==============================
# SECTION 5 - MATERIAL DETAILS
# ==============================

def format_material_details(text):

    material_details = []
    total_quantity = 0
    total_amount = 0.0

    table_match = re.search(
        r'Sl.*?Description.*?\n(.*?)(?=\nAmount Chargeable)',
        text,
        re.DOTALL | re.IGNORECASE
    )

    if table_match:
        table_block = table_match.group(1)

        # Flexible item pattern (works for both layouts)
        item_match = re.search(
            r'(\d+)\s+(.+?)\s+(\d{6,8}).*?([\d,]+\.\d{2})\s*$',
            table_block,
            re.DOTALL
        )

        if item_match:
            sr_no = item_match.group(1)
            description_raw = item_match.group(2).strip()
            hsn = item_match.group(3)
            amount = item_match.group(4)

            material_details.append({
                "Sr No": sr_no,
                "Description Of Goods": description_raw,
                "HSN/SAC": hsn,
                "Quantity": "",
                "Rate (Including Tax)": "",
                "Rate": "",
                "Per": "",
                "Discount %": "",
                "Amount": amount
            })

        # Extract Total Amount safely
        total_match = re.search(
            r'Total.*?([\d,]+\.\d{2})',
            table_block
        )

        if total_match:
            total_amount = float(total_match.group(1).replace(",", ""))

        text = text.replace(table_match.group(0), "")

    formatted_section = "\n========== MATERIAL DETAILS ==========\n"

    for item in material_details:
        for key, value in item.items():
            formatted_section += f"{key}: {value}\n"
        formatted_section += "--------------------------------------\n"

    formatted_section += f"Total Quantity: {total_quantity}\n"
    formatted_section += f"Total Amount: {total_amount:,.2f}\n"
    formatted_section += "=======================================\n\n"

    return formatted_section, text.strip(), total_amount



# ==============================
# SECTION 6 - BANKING DETAILS
# ==============================

def format_banking_details(text):

    banking_details = {
        "Bank Name": "",
        "Account Number": "",
        "Branch": "",
        "IFSC Code": ""
    }

    # Extract block
    bank_block_match = re.search(
        r"Company'?s Bank Details(.*?)(?=Customer's Seal|SUBJECT TO)",
        text,
        re.DOTALL | re.IGNORECASE
    )

    if bank_block_match:
        bank_block = bank_block_match.group(1)

        lines = [l.strip() for l in bank_block.split("\n") if l.strip()]

        # Remove label-only lines
        cleaned_lines = []
        for line in lines:
            if line.lower() in [
                "bank name",
                "a/c no.",
                "alc no.",
                "branch & ifs code",
                "branch & ifsc code"
            ]:
                continue
            cleaned_lines.append(line)

        # Bank Name → first line containing BANK and not label
        for line in cleaned_lines:
            if "BANK" in line.upper():
                banking_details["Bank Name"] = line
                break

        # Account Number → numeric line (10+ digits)
        for line in cleaned_lines:
            if re.fullmatch(r'\d{8,}', line):
                banking_details["Account Number"] = line
                break

        # IFSC → pattern 4 letters + 0 + 6 digits
        ifsc_match = re.search(r'\b[A-Z]{4}0[A-Z0-9]{6}\b', bank_block)
        if ifsc_match:
            banking_details["IFSC Code"] = ifsc_match.group(0)

        # Branch → text before IFSC
        branch_match = re.search(
            r'([A-Za-z,\s]+)&\s*[A-Z]{4}0[A-Z0-9]{6}',
            bank_block
        )
        if branch_match:
            banking_details["Branch"] = branch_match.group(1).strip()

        # Remove bank block
        text = text.replace(bank_block_match.group(0), "")

    text = re.sub(r'\n\s*\n+', '\n\n', text).strip()

    formatted_section = "\n========== BANKING DETAILS ==========\n"
    for key, value in banking_details.items():
        formatted_section += f"{key}: {value}\n"
    formatted_section += "======================================\n\n"

    return formatted_section, text


# ==============================
# SECTION 7 - AMOUNT DETAILS
# ==============================
def format_amount_details(text, invoice_total_amount):

    amount_details = {
        "HSN/SAC": "",
        "Taxable Value": "",
        "CGST Rate": "",
        "CGST Amount": "",
        "SGST Rate": "",
        "SGST Amount": "",
        "Total Tax Amount": "",
        "Net Amount": "",
        "Amount in Words": ""
    }

    # Extract Tax Summary Row
    tax_row_match = re.search(
        r'(\d{6,8})\s+([\d,]+\.\d{2})\s+(\d+)\s+([\d,]+\.\d{2})\s+(\d+)\s+([\d,]+\.\d{2})\s+([\d,]+\.\d{2})',
        text
    )

    if tax_row_match:
        amount_details["HSN/SAC"] = tax_row_match.group(1)
        amount_details["Taxable Value"] = tax_row_match.group(2)
        amount_details["CGST Rate"] = tax_row_match.group(3) + "%"
        amount_details["CGST Amount"] = tax_row_match.group(4)
        amount_details["SGST Rate"] = tax_row_match.group(5) + "%"
        amount_details["SGST Amount"] = tax_row_match.group(6)
        amount_details["Total Tax Amount"] = tax_row_match.group(7)

    # Use total from material section
    if invoice_total_amount:
        amount_details["Net Amount"] = f"{invoice_total_amount:,.2f}"

    # Extract Amount in Words
    amount_words_match = re.search(
        r'INR\s+([A-Za-z\s]+Only)',
        text
    )

    if amount_words_match:
        amount_details["Amount in Words"] = "INR " + amount_words_match.group(1).strip()
        
    round_off_match = re.search(r'ROUND OFF\s+([\d.]+)', text, re.IGNORECASE)
    if round_off_match:
        amount_details["Round Off"] = round_off_match.group(1)


    formatted_section = "\n========== AMOUNT DETAILS ==========\n"

    for key, value in amount_details.items():
        formatted_section += f"{key}: {value}\n"

    formatted_section += "=====================================\n\n"

    return formatted_section, text


# ==========================================================
# TEXT → JSON CONVERSION
# (FROM text_to_json_miracle.py)
# ==========================================================

def convert_text_to_json(txt_file_path):

    if not txt_file_path or not os.path.exists(txt_file_path):
        raise FileNotFoundError(txt_file_path)

    with open(txt_file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    data = {}
    current_section = None
    in_material_section = False
    current_item = None
    items = []
    total_summary = {}

    for line in lines:
        line = line.rstrip()

        section_match = re.match(r"=+\s+(.+?)\s+=+", line)
        if section_match:

            if current_section and in_material_section:
                if current_item:
                    items.append(current_item)
                    current_item = None
                data[current_section]["Items"] = items
                data[current_section]["TOTAL SUMMARY"] = total_summary

            current_section = section_match.group(1).strip()
            data[current_section] = {}

            in_material_section = "MATERIAL" in current_section.upper()
            current_item = None
            items = []
            total_summary = {}

            continue

        if not current_section or not line.strip():
            continue

        if in_material_section:

            if line.startswith("--------------------------------"):
                if current_item:
                    items.append(current_item)
                    current_item = None
                continue

            if line.startswith("Total Quantity") or line.startswith("Total Amount"):
                kv = re.match(r"\s*(.+?)\s*:\s*(.*)", line)
                if kv:
                    total_summary[kv.group(1).strip()] = kv.group(2).strip()
                continue

            kv = re.match(r"\s*(.+?)\s*:\s*(.*)", line)
            if kv:
                if current_item is None:
                    current_item = {}
                key = kv.group(1).strip()
                value = kv.group(2).strip()
                current_item[key] = value
                continue

        kv = re.match(r"\s*(.+?)\s*:\s*(.+)", line)
        if kv:
            key = kv.group(1).strip()
            value = kv.group(2).strip()
            data[current_section][key] = value

    if in_material_section:
        if current_item:
            items.append(current_item)
        if items:
            data[current_section]["Items"] = items
        if total_summary:
            data[current_section]["TOTAL SUMMARY"] = total_summary

    return data


# ==========================================================
# MAIN PROCESSOR
# ==========================================================

def process_miracle_invoice():

    if not os.path.exists(INVOICE_FOLDER):
        print(f"[ERROR] Folder not found: {INVOICE_FOLDER}")
        return

    files = os.listdir(INVOICE_FOLDER)

    image_file = None
    pdf_file = None

    for file in files:
        file_lower = file.lower()
        full_path = os.path.join(INVOICE_FOLDER, file)

        if any(file_lower.endswith(ext) for ext in IMAGE_EXTENSIONS):
            image_file = full_path
            break

        elif file_lower.endswith(PDF_EXTENSION):
            pdf_file = full_path

    if image_file:
        invoice_path = image_file
        print(f"📷 Using image file: {invoice_path}")

    elif pdf_file:
        invoice_path = pdf_file
        print(f"📄 Using PDF file: {invoice_path}")

    else:
        print("❌ No invoice found in miracle folder.")
        return


    # ======================================================
    # OCR
    # ======================================================

    if invoice_path.lower().endswith(tuple(IMAGE_EXTENSIONS)):
        extracted_text = ocr_image(invoice_path)

    else:
        extracted_text = ocr_pdf_first_page(invoice_path)


    # ======================================================
    # NORMALIZE TEXT
    # ======================================================

    cleaned_text = normalize_text(extracted_text)


    # ======================================================
    # FORMAT SECTIONS
    # ======================================================

    company_section, remaining_text = format_company_details(cleaned_text)

    invoice_section, remaining_text = format_invoice_details(remaining_text)

    transport_section, remaining_text = format_transportation_details(remaining_text)

    billing_section, remaining_text = format_billing_details(remaining_text)

    material_section, remaining_text, invoice_total_amount = format_material_details(remaining_text)

    banking_section, remaining_text = format_banking_details(remaining_text)

    amount_section, remaining_text = format_amount_details(
        remaining_text,
        invoice_total_amount
    )


    # ======================================================
    # BUILD FINAL TEXT
    # ======================================================

    formatted_text = (
        company_section +
        invoice_section +
        transport_section +
        billing_section +
        material_section +
        banking_section +
        amount_section
    )


    # ======================================================
    # SAVE TEXT
    # ======================================================

    with open(TEXT_OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(formatted_text)

    print(f"✅ Text saved → {TEXT_OUTPUT_FILE}")


    # ======================================================
    # CONVERT TO JSON
    # ======================================================

    json_data = convert_text_to_json(TEXT_OUTPUT_FILE)

    invoice_number = json_data.get(
        "INVOICE DETAILS", {}
    ).get(
        "Invoice Number", "invoice"
    )

    safe_invoice_number = re.sub(r'[\\/:"*?<>|]', "_", invoice_number)

    json_output_path = os.path.join(
        OUTPUT_FOLDER,
        f"{safe_invoice_number}.json"
    )

    with open(json_output_path, "w", encoding="utf-8") as jf:
        json.dump(json_data, jf, indent=4)

    print(f"✅ JSON saved → {json_output_path}")


# ==========================================================
# ENTRY POINT
# ==========================================================

if __name__ == "__main__":
    process_miracle_invoice()