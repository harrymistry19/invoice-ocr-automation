import os
import re
import pdfplumber
import pytesseract
from PIL import Image
from pdf2image import convert_from_path

# =====================================
# FOLDER CONFIGURATION
# =====================================

INPUT_FOLDER = "invoices/colourchemical"
OUTPUT_FOLDER = "output/colourchemical"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# If needed uncomment and adjust
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


# =====================================
# PDF TEXT EXTRACTION
# =====================================

def extract_text_from_pdf(pdf_path):

    text = ""

    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()

                if page_text:
                    text += page_text + "\n"

        # fallback OCR if needed
        if text.strip() == "":
            images = convert_from_path(pdf_path)

            for img in images:
                text += pytesseract.image_to_string(img)

    except Exception as e:
        print("Error reading PDF:", e)

    return text


# =====================================
# IMAGE OCR
# =====================================

def extract_text_from_image(image_path):

    try:
        img = Image.open(image_path)
        text = pytesseract.image_to_string(img)
        return text

    except Exception as e:
        print("Error reading image:", e)
        return ""


# =====================================
# SECTION 1 - COMPANY DETAILS
# =====================================

def format_company_details(text):

    lines = text.splitlines()

    company_name = lines[0].strip() if lines else ""

    owner_match = re.search(r"Name\s*:\s*(.+)", text)
    owner_name = owner_match.group(1).strip() if owner_match else ""

    phone_match = re.search(r"Phone\s*:\s*(\d+)", text)
    phone = phone_match.group(1) if phone_match else ""

    email_match = re.search(r"Email\s*:\s*([\w\.-]+@[\w\.-]+)", text)
    email = email_match.group(1) if email_match else ""

    gst_match = re.search(r"GSTIN\s*:\s*([A-Z0-9]+)", text)
    gstin = gst_match.group(1) if gst_match else ""

    # Address extraction (clean)
    address_match = re.search(
        r"Name\s*:.*?\n(.*?),\s*Phone",
        text
    )

    address_line = address_match.group(1).strip() if address_match else ""

    city_match = re.search(r"Vadodara,Gujarat\s*-\s*390\s*018", text)

    city_line = city_match.group(0) if city_match else ""

    address = f"{address_line}, {city_line}"

    # Remove entire header block
    header_pattern = r"Super Chem.*?TAX INVOICE TRIPLICATE FOR SUPPLIER"
    remaining_text = re.sub(header_pattern, "", text, flags=re.DOTALL)

    section = ""
    section += "==============================\n"
    section += "        COMPANY DETAILS\n"
    section += "==============================\n\n"

    section += f"Company Name   : {company_name}\n"
    section += f"Owner Name     : {owner_name}\n"
    section += f"Address        : {address}\n"
    section += f"Phone          : {phone}\n"
    section += f"Email          : {email}\n"
    section += f"GSTIN          : {gstin}\n"

    return section, remaining_text


def format_invoice_details(text):

    import re

    invoice_no = ""
    invoice_date = ""
    challan_date = ""
    due_date = ""
    lr_no = ""
    vehicle_no = ""

    # -----------------------------
    # Extract invoice values
    # -----------------------------

    m = re.search(r"Invoice\s*No\.?\s*([A-Z0-9\/\-]+)", text)
    if m:
        invoice_no = m.group(1)

    m = re.search(r"Invoice\s*Date\.?\s*([0-9\-\/]+)", text)
    if m:
        invoice_date = m.group(1)

    m = re.search(r"Challan\s*Date\s*([0-9\-\/]+)", text)
    if m:
        challan_date = m.group(1)

    m = re.search(r"Due\s*Date\s*([0-9\-\/]+)", text)
    if m:
        due_date = m.group(1)

    # -----------------------------
    # Extract LR number safely
    # -----------------------------

    m = re.search(r"L\.R\.\s*No\.?\s*([^\n]*)", text)
    if m:
        value = m.group(1).strip()
        if value and not value.startswith("Vehicle"):
            lr_no = value

    # -----------------------------
    # Extract Vehicle number safely
    # -----------------------------

    m = re.search(r"Vehicle\s*No\.?\s*([^\n]*)", text)
    if m:
        value = m.group(1).strip()
        if value and not value.startswith("GSTIN"):
            vehicle_no = value

    # -----------------------------
    # Remove labels from remaining text
    # -----------------------------

    text = re.sub(r"Invoice\s*No\.?\s*[A-Z0-9\/\-]+", "", text)
    text = re.sub(r"Invoice\s*Date\.?\s*[0-9\-\/]+", "", text)
    text = re.sub(r"Challan\s*Date\s*[0-9\-\/]+", "", text)

    text = re.sub(r"Due\s*Date", "", text)
    text = re.sub(r"L\.R\.\s*No\.?", "", text)
    text = re.sub(r"Vehicle\s*No\.?", "", text)

    # -----------------------------
    # Format section
    # -----------------------------

    section = ""
    section += "\n==============================\n"
    section += "        INVOICE DETAILS\n"
    section += "==============================\n\n"

    section += f"Invoice Number : {invoice_no}\n"
    section += f"Invoice Date   : {invoice_date}\n"
    section += f"Challan Date   : {challan_date}\n"
    section += f"Due Date       : {due_date}\n"
    section += f"L.R. Number    : {lr_no}\n"
    section += f"Vehicle Number : {vehicle_no}\n"

    return section, text


def format_billing_details(text):

    import re

    party_name = ""
    address = ""
    phone = ""
    gstin = ""
    place_supply = ""

    lines = text.splitlines()

    addr_line1 = ""
    addr_line2 = ""

    for i, line in enumerate(lines):

        line = line.strip()

        # Party Name
        if line.startswith("M/S"):
            party_name = line.replace("M/S", "").strip()

        # Address line
        elif line.startswith("Address"):
            addr_line1 = line.replace("Address", "").strip().rstrip(",")

            if i + 1 < len(lines):
                addr_line2 = lines[i + 1].strip()

        # Phone
        elif line.startswith("Phone"):
            phone = line.replace("Phone", "").strip()

        # GSTIN
        elif line.startswith("GSTIN"):
            gstin = line.replace("GSTIN", "").strip()

        # Place of Supply
        elif line.startswith("Place of"):
            place_supply = line.replace("Place of", "").strip()
            place_supply = place_supply.replace("(", "").replace(")", "").strip()

            # Format as STATE (CODE)
            parts = place_supply.split()
            if len(parts) >= 2:
                place_supply = f"{parts[0]} ({parts[-1]})"

    # Join address cleanly
    if addr_line1 or addr_line2:
        address = f"{addr_line1}, {addr_line2}".strip(", ")

    # -----------------------------
    # Remove extracted lines
    # -----------------------------

    text = re.sub(r"Customer Detail", "", text)
    text = re.sub(r"M/S\s+.+", "", text)
    text = re.sub(r"Address\s+.+", "", text)
    text = re.sub(r"\nMAVELIKARA.+", "", text)
    text = re.sub(r"Phone\s+[0-9,\s\-]+", "", text)
    text = re.sub(r"GSTIN\s+[A-Z0-9]+", "", text)
    text = re.sub(r"Place\s+of\s+.+", "", text)

    # -----------------------------
    # Format Section
    # -----------------------------

    section = ""
    section += "\n==============================\n"
    section += "        BILLING DETAILS\n"
    section += "==============================\n\n"

    section += f"Party Name      : {party_name}\n"
    section += f"Address         : {address}\n"
    section += f"Phone           : {phone}\n"
    section += f"GSTIN           : {gstin}\n"
    section += f"Place of Supply : {place_supply}\n"

    return section, text


def format_material_details(text):

    import re

    items = []

    qty_total = 0
    taxable_total = 0
    igst_amount_total = 0
    grand_total = 0

    lines = text.splitlines()

    for line in lines:

        line = line.strip()

        if re.match(r"^\d+\s", line):

            parts = line.split()

            if len(parts) < 9:
                continue

            sr_no = parts[0]

            total = parts[-1]
            igst_amount = parts[-2]
            igst_percent = parts[-3]
            taxable_value = parts[-4]
            rate = parts[-5]
            qty = parts[-6]
            hsn = parts[-7]

            product_name = " ".join(parts[1:-7])

            items.append({
                "sr_no": sr_no,
                "product": product_name,
                "hsn": hsn,
                "qty": qty,
                "rate": rate,
                "taxable": taxable_value,
                "igst_percent": igst_percent,
                "igst_amount": igst_amount,
                "total": total
            })

            qty_total += int(qty)
            taxable_total += int(taxable_value)
            igst_amount_total += int(igst_amount)
            grand_total += int(total)

    # ---------------------------------
    # Remove material table lines
    # ---------------------------------

    text = re.sub(r"\n\d+\s.+", "", text)
    text = re.sub(r"Supply", "", text)
    text = re.sub(r"Qty Taxable", "", text)
    text = re.sub(r"Sr\.No.+", "", text)
    text = re.sub(r"\(In KG\).+", "", text)
    text = re.sub(r"Amount % Amount", "", text)
    text = re.sub(r"Total\s+\d+\s+\d+\s+\d+\s+\d+", "", text)

    # ---------------------------------
    # Format section
    # ---------------------------------

    section = ""
    section += "\n==============================\n"
    section += "        MATERIAL DETAILS\n"
    section += "==============================\n\n"

    for item in items:

        section += f"Sr.No          : {item['sr_no']}\n"
        section += f"Product Name   : {item['product']}\n"
        section += f"HSN/SAC        : {item['hsn']}\n"
        section += f"Quantity       : {item['qty']}\n"
        section += f"Rate           : {item['rate']}\n"
        section += f"Taxable Value  : {item['taxable']}\n"
        section += f"IGST %         : {item['igst_percent']}\n"
        section += f"IGST Amount    : {item['igst_amount']}\n"
        section += f"Total          : {item['total']}\n"

        section += "\n--------------------------------\n\n"

    section += "=========== SUMMARY ===========\n\n"

    section += f"Total Quantity     : {qty_total}\n"
    section += f"Total Taxable Amt  : {taxable_total}\n"
    section += f"Total IGST Amount  : {igst_amount_total}\n"
    section += f"Grand Total        : {grand_total}\n"

    return section, text

def format_amount_details(text):

    import re

    taxable_amount = ""
    igst = ""
    total_tax = ""
    total_amount = ""
    amount_words = ""

    # -----------------------------
    # Extract values
    # -----------------------------

    m = re.search(r"Taxable Amount\s+(\d+)", text)
    if m:
        taxable_amount = m.group(1)

    m = re.search(r"Add IGST\s+(\d+)", text)
    if m:
        igst = m.group(1)

    m = re.search(r"Total Tax\s+(\d+)", text)
    if m:
        total_tax = m.group(1)

    m = re.search(r"Total Amount After Tax\s+₹?\s*([\d,]+)", text)
    if m:
        total_amount = m.group(1).replace(",", "")

    m = re.search(r"([A-Z\s]+ONLY)", text)
    if m:
        amount_words = m.group(1).strip()

    # -----------------------------
    # Remove extracted lines
    # -----------------------------

    text = re.sub(r"Total in words Taxable Amount\s+\d+", "", text)
    text = re.sub(r"Add IGST\s+\d+", "", text)
    text = re.sub(r"Bank Details Total Tax\s+\d+", "", text)
    text = re.sub(r"Total Amount After Tax\s+₹?\s*[\d,]+", "", text)
    text = re.sub(r"[A-Z\s]+ONLY", "", text)

    # -----------------------------
    # Format section
    # -----------------------------

    section = ""
    section += "\n==============================\n"
    section += "          AMOUNT DETAILS\n"
    section += "==============================\n\n"

    section += f"Taxable Amount      : {taxable_amount}\n"
    section += f"IGST                : {igst}\n"
    section += f"Total Tax           : {total_tax}\n"
    section += f"Total Amount        : {total_amount}\n"
    section += f"Amount In Words     : {amount_words}\n"

    return section, text


def format_banking_details(text):

    import re

    bank_name = ""
    branch_name = ""
    account_number = ""
    ifsc = ""

    # -----------------------------
    # Extract values
    # -----------------------------

    m = re.search(r"Bank Name\s+(.+)", text)
    if m:
        bank_name = m.group(1).strip()

    m = re.search(r"Branch Name\s+(.+)", text)
    if m:
        branch_name = m.group(1).strip()

    m = re.search(r"Bank Account Number\s+(\d+)", text)
    if m:
        account_number = m.group(1)

    m = re.search(r"Bank Branch IFSC\s+([A-Z0-9]+)", text)
    if m:
        ifsc = m.group(1)

    # -----------------------------
    # Remove extracted lines
    # -----------------------------

    text = re.sub(r"Bank Name\s+.+", "", text)
    text = re.sub(r"Branch Name\s+.+", "", text)
    text = re.sub(r"Bank Account Number\s+\d+", "", text)
    text = re.sub(r"Bank Branch IFSC\s+[A-Z0-9]+", "", text)

    # -----------------------------
    # Format section
    # -----------------------------

    section = ""
    section += "\n==============================\n"
    section += "        BANKING DETAILS\n"
    section += "==============================\n\n"

    section += f"Bank Name       : {bank_name}\n"
    section += f"Branch Name     : {branch_name}\n"
    section += f"Account Number  : {account_number}\n"
    section += f"IFSC Code       : {ifsc}\n"

    return section, text

# =====================================
# Extract Function Used By Main Pipeline
# =====================================

def run_extract_text(invoice_path):

    file_name = os.path.basename(invoice_path)
    name, ext = os.path.splitext(file_name)
    ext = ext.lower()

    print(f'Processing invoice "{file_name}"')

    # ----------------------------------
    # OCR based on file type
    # ----------------------------------

    if ext in [".jpg", ".jpeg", ".png", ".tiff"]:
        raw_text = extract_text_from_image(invoice_path)

    elif ext == ".pdf":
        raw_text = extract_text_from_pdf(invoice_path)

    else:
        raise ValueError("Unsupported file format")

    # ----------------------------------
    # Section Formatting
    # ----------------------------------

    company_section, remaining_text = format_company_details(raw_text)

    invoice_section, remaining_text = format_invoice_details(remaining_text)

    billing_section, remaining_text = format_billing_details(remaining_text)

    material_section, remaining_text = format_material_details(remaining_text)

    amount_section, remaining_text = format_amount_details(remaining_text)

    banking_section, remaining_text = format_banking_details(remaining_text)

    # ----------------------------------
    # Combine Sections
    # ----------------------------------

    formatted_text = (
        company_section
        + "\n\n"
        + invoice_section
        + "\n\n"
        + billing_section
        + "\n\n"
        + material_section
        + "\n\n"
        + amount_section
        + "\n\n"
        + banking_section
    )

    # ----------------------------------
    # Save Output
    # ----------------------------------

    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    output_file = os.path.join(OUTPUT_FOLDER, f"{name}.txt")

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(formatted_text)

    print(f"Output created @ {output_file}")

    return output_file