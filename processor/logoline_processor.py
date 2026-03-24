import os
import re
import json
from matplotlib import text
import pytesseract
from PIL import Image
import pdf2image


# ------------------------------------------
# FOLDER CONFIGURATION
# ------------------------------------------

INPUT_FOLDER = os.path.join("invoices", "logoline_erp")

OUTPUT_FOLDER = os.path.join("output", "logoline_erp")
TEXT_OUTPUT_FILE = os.path.join(OUTPUT_FOLDER, "demo_text.txt")

os.makedirs(OUTPUT_FOLDER, exist_ok=True)


# ------------------------------------------
# OCR FUNCTIONS (UNCHANGED)
# ------------------------------------------

def extract_text_from_image(image_path):
    image = Image.open(image_path)
    return pytesseract.image_to_string(image, lang="eng")


def extract_text_from_pdf(pdf_path):
    pages = pdf2image.convert_from_path(pdf_path)
    full_text = ""
    for page in pages:
        full_text += pytesseract.image_to_string(page, lang="eng") + "\n"
    return full_text


# ------------------------------------------
# COMPANY DETAILS
# ------------------------------------------

def get_company_details():
    return """
==================== COMPANY DETAILS ====================

Company Name      : Logoline Enterprise
Company Address   : 103 1st Floor Green Plaza, L.P Savani School Circle, New Adajan Road, Surat, Gujarat - 395009, India
GSTIN             : 24AVZPG7614G1Z9
Phone Number      : 02612730510
Sales Number      : 9925435034
Service Number    : 8460706458
Email             : logolineenterprise@gmail.com


"""


# -------------------------------
# SECTION 2: INVOICE DETAILS
# -------------------------------

def extract_invoice_details(text):
    invoice_no = ""
    invoice_date = ""
    reverse_charge = ""
    bill_type = ""
    place_of_supply = ""

    # Invoice No
    match = re.search(r"Invoice\s*No\.?\s*:\s*([A-Za-z0-9\/\-]+)", text)
    if match:
        invoice_no = match.group(1)

    # Invoice Date
    match = re.search(r"Invoice\s*Date\s*:\s*([0-9\/\-]+)", text)
    if match:
        invoice_date = match.group(1)

    # Reverse Charge
    match = re.search(r"Reverse\s*Charge\s*:\s*(\w+)", text)
    if match:
        reverse_charge = match.group(1)

    # Bill Type
    match = re.search(r"Bill\s*Type\s*:\s*(\w+)", text)
    if match:
        bill_type = match.group(1)

    # Place of Supply (stop before Station or newline)
    match = re.search(r"Place\s*of\s*Supply\s*:\s*(.*)", text)
    if re.match:
        full_value = match.group(1).strip()

    # Remove anything after "Station"
        if "Station" in full_value:
            full_value = full_value.split("Station")[0].strip()

        place_of_supply = full_value


    formatted_section = f"""
==================== INVOICE DETAILS ====================

Invoice Number    : {invoice_no}
Invoice Date      : {invoice_date}
Reverse Charge    : {reverse_charge}
Bill Type         : {bill_type}
Place of Supply   : {place_of_supply}


"""

    return formatted_section


def extract_transportation_details():
    formatted_section = """
==================== TRANSPORTATION DETAILS ====================

Transporter Name  : None
Vehicle Number    : None
LR Number         : None
E-Way Bill No     : None
Dispatch Date     : None



"""
    return formatted_section


# -------------------------------
# SECTION 4: BILLING DETAILS
# -------------------------------

def extract_billing_details(text):
    customer_name = ""
    address_lines = []
    city = ""
    state = ""
    pincode = ""
    gstin = ""
    state_code = ""
    phone = ""
    contact_person = ""

    lines = text.split("\n")

    billing_start_index = None

    # Find billing header
    for i, line in enumerate(lines):
        if "Customer Name & Billing Address" in line:
            billing_start_index = i
            break

    if billing_start_index is not None:
        for line in lines[billing_start_index + 1:]:
            clean_line = line.strip()

            if not clean_line:
                continue

            # Stop if customer name repeats (shipping block starts)
            if address_lines and clean_line == address_lines[0]:
                break

            # Stop at Document extra info
            if "Document extra info" in clean_line:
                break

            # Stop at GSTIN
            if "GSTIN" in clean_line.upper():
                break

            address_lines.append(clean_line)

    # First line = customer name
    if address_lines:
        customer_name = address_lines[0]
        address_lines = address_lines[1:]

    # Detect city, state & pincode
    for line in address_lines:
        if "Surat" in line:
            city = "Surat"
        if "Gujarat" in line:
            state = "Gujarat"

        pin_match = re.search(r"\b\d{6}\b", line)
        if pin_match:
            pincode = pin_match.group()

    # Remove duplicate pincode lines from address
    cleaned_address_lines = []
    for line in address_lines:
        if pincode and pincode in line:
            # remove pincode from address line
            line = line.replace(pincode, "").replace("-", "").strip()
        cleaned_address_lines.append(line)

    full_address = " ".join(cleaned_address_lines)

    # Extract GSTIN
    match = re.search(r"GSTIN\s*/?\s*UIN\s*:\s*([A-Z0-9]+)", text, re.IGNORECASE)
    if match:
        gstin = match.group(1)

    # Extract Phone
    match = re.search(r"Phone\s*:\s*(\d+)", text)
    if match:
        phone = match.group(1)

    # Extract State Code
    match = re.search(r"State\s*Code\s*:\s*(\d+)", text)
    if match:
        state_code = match.group(1)

    # Extract Contact Person
    match = re.search(r"Party\s*Contact\s*Person\s*:\s*([A-Za-z\s]+)", text)
    if match:
        contact_person = match.group(1).strip()

        if "Salesman" in contact_person:
            contact_person = contact_person.split("Salesman")[0].strip()

    formatted_section = f"""
==================== BILLING DETAILS ====================

Customer Name        : {customer_name}
Address              : {full_address}
City                 : {city}
State                : {state}
Pincode              : {pincode}
State Code           : {state_code}
GSTIN / UIN          : {gstin}
Phone Number         : {phone}
Party Contact Person : {contact_person}



"""

    return formatted_section


# (Material, Bank, Amount functions remain EXACTLY same — omitted here for brevity in explanation but should stay unchanged)

# --- KEEP YOUR extract_material_details()
# --- KEEP YOUR extract_bank_details()
# --- KEEP YOUR extract_amount_details()


# -------------------------------
# SECTION 5: MATERIAL DETAILS
# -------------------------------

def extract_material_details(text):
    lines = text.split("\n")

    material_rows = []
    table_started = False

    for line in lines:
        clean_line = line.strip()

        # Detect table start
        if "SNo" in clean_line:
            table_started = True
            continue

        if not table_started:
            continue

        # Stop at Total
        if clean_line.startswith("Total"):
            break

        # Process only lines that start with serial number
        if re.match(r"^\d+\s", clean_line):

            row = {}

            # Serial Number
            sno_match = re.match(r"^(\d+)", clean_line)
            row["SNo"] = sno_match.group(1) if sno_match else ""

            # HSN (8 digits)
            hsn_match = re.search(r"\b\d{8}\b", clean_line)
            row["HSN"] = hsn_match.group() if hsn_match else ""

            # Amount (last currency format)
            amount_match = re.findall(r"\d{1,3}(?:,\d{3})*\.\d{2}", clean_line)
            row["Amount"] = amount_match[-1] if amount_match else ""

            # Rate (second last float with decimals)
            float_matches = re.findall(r"\b\d+\.\d{2}\b", clean_line)
            row["Rate"] = float_matches[-2] if len(float_matches) >= 2 else ""

            # Quantity
            qty_match = re.search(r"\b\d+\.\d{2}\b", clean_line)
            row["Qty"] = qty_match.group() if qty_match else ""

            # UOM
            uom_match = re.search(r"\bNOS\b", clean_line, re.IGNORECASE)
            row["UOM"] = "NOS" if uom_match else ""

            # Discount (not present in template)
            row["Discount"] = "0"

            # Description (text before HSN)
            desc_part = clean_line

            if row["HSN"]:
                desc_part = desc_part.split(row["HSN"])[0]

            desc_part = re.sub(r"^\d+\s*", "", desc_part)  # remove S.No
            desc_part = desc_part.replace("|", " ")       # remove pipe symbols
            desc_part = desc_part.replace("]", " ")       # remove OCR bracket noise
            desc_part = re.sub(r"\s+", " ", desc_part)    # normalize spaces
            row["Description"] = desc_part.strip()


            material_rows.append(row)

    # --------------------------
    # Format Output
    # --------------------------

    formatted_section = "\n==================== MATERIALS DETAILS ====================\n"


    total_qty = 0.0
    total_amount = 0.0

    for idx, row in enumerate(material_rows, start=1):

        try:
            total_qty += float(row["Qty"])
        except:
            pass

        try:
            total_amount += float(row["Amount"].replace(",", ""))
        except:
            pass

        formatted_section += f"""
Item {idx}
  S.No         : {row['SNo']}
  Description  : {row['Description']}
  HSN/SAC      : {row['HSN']}
  Quantity     : {row['Qty']}
  UOM          : {row['UOM']}
  Item Rate    : {row['Rate']}
  Discount     : {row['Discount']}
  Tax          : 18 %
  Amount       : {row['Amount']}
"""

    formatted_section += "\nTOTAL SUMMARY\n"
    formatted_section += f"  Total Quantity  : {total_qty}\n"
    formatted_section += f"  Grand Total     : {total_amount:.2f}\n"
    

    return formatted_section


# -------------------------------
# SECTION 6: BANK DETAILS
# -------------------------------

def extract_bank_details(text):
    account_no = ""
    bank_name = ""
    ifsc_code = ""
    branch = ""

    # Extract full bank details line
    match = re.search(r"Bank\s+Details\s*:\s*(.*)", text, re.IGNORECASE)
    if match:
        bank_line = match.group(1)

        # Account Number
        acc_match = re.search(r"A\/c\s*No\.?\s*([\d]+)", bank_line, re.IGNORECASE)
        if acc_match:
            account_no = acc_match.group(1)

        # Bank Name
        bank_match = re.search(r"Bank\s*([A-Z\s]+)", bank_line)
        if bank_match:
            bank_name = bank_match.group(1).strip()

        # IFSC Code
        ifsc_match = re.search(r"IFS\s*Code\s*([A-Z0-9]+)", bank_line, re.IGNORECASE)
        if ifsc_match:
            ifsc_code = ifsc_match.group(1)

        # Branch
        branch_match = re.search(r"Branch\s*(.*)", bank_line, re.IGNORECASE)
        if branch_match:
            branch = branch_match.group(1).strip()

    formatted_section = f"""
==================== BANK DETAILS ====================

Account Number : {account_no}
Bank Name      : {bank_name}
IFSC Code      : {ifsc_code}
Branch         : {branch}


"""

    return formatted_section


# -------------------------------
# SECTION 7: AMOUNT DETAILS
# -------------------------------

def extract_amount_details(text):
    tax_rate = ""
    taxable_value = ""
    cgst = ""
    sgst = ""
    igst = ""
    total_tax = ""
    bill_total = ""
    tax_in_words = ""
    bill_in_words = ""

    # TAX LINE (contains rate + numeric values)
    tax_line_match = re.search(r"TAX\s*@\s*\d+%.*", text, re.IGNORECASE)
    if tax_line_match:
        tax_line = tax_line_match.group()

        # Tax Rate
        rate_match = re.search(r"TAX\s*@\s*(\d+%)", tax_line, re.IGNORECASE)
        if rate_match:
            tax_rate = rate_match.group(1)

        # Extract all monetary values from line
        numbers = re.findall(r"\d{1,3}(?:,\d{3})*\.\d{2}", tax_line)

        if len(numbers) >= 5:
            taxable_value = numbers[0]
            cgst = numbers[1]
            sgst = numbers[2]
            igst = numbers[3]
            total_tax = numbers[4]

    # Bill Total
    bill_total_match = re.search(r"Bill\s*Total\s*([\d,]+\.\d{2})", text, re.IGNORECASE)
    if bill_total_match:
        bill_total = bill_total_match.group(1)

    # Tax Amount in Words
    tax_words_match = re.search(r"Tax\s*Amount\s*;?\s*INR\s*(.*)", text, re.IGNORECASE)
    if tax_words_match:
        tax_in_words = tax_words_match.group(1).strip()

    # Bill Amount in Words
    bill_words_match = re.search(r"Bill\s*Amount\s*;?\s*INR\s*(.*)", text, re.IGNORECASE)
    if bill_words_match:
        bill_in_words = bill_words_match.group(1).strip()

    formatted_section = f"""
==================== AMOUNT DETAILS ====================

Tax Rate            : {tax_rate}
Taxable Value       : {taxable_value}
CGST Amount         : {cgst}
SGST Amount         : {sgst}
IGST Amount         : {igst}
Total Tax           : {total_tax}
Bill Total          : {bill_total}

Tax Amount (Words)  : {tax_in_words}
Bill Amount (Words) : {bill_in_words}


"""

    return formatted_section

# ------------------------------------------
# TEXT → JSON (UNCHANGED)
# ------------------------------------------

def convert_text_to_json(txt_file_path):

    if not txt_file_path or not os.path.exists(txt_file_path):
        raise FileNotFoundError(txt_file_path)

    base_dir = os.path.dirname(txt_file_path)

    invoice_number = "invoice"

    with open(txt_file_path, "r", encoding="utf-8") as f:
        text = f.read()

    match = re.search(r"Invoice Number\s*:\s*(.+)", text)

    if match:
        invoice_number = match.group(1).strip()
        invoice_number = invoice_number.replace("/", "-")

    json_file_path = os.path.join(base_dir, invoice_number + ".json")

    with open(txt_file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    data = {}
    current_section = None
    current_items = []
    current_item = None
    in_material_section = False
    in_total_summary = False

    for line in lines:

        line = line.rstrip()

        section_match = re.match(r"=+\s*(.+?)\s*=+", line)

        if section_match:

            if current_section and current_items:
                data[current_section]["Items"] = current_items

            current_section = section_match.group(1).strip()
            data[current_section] = {}
            current_items = []
            current_item = None
            in_material_section = "MATERIAL" in current_section.upper()
            in_total_summary = False
            continue

        if not current_section or not line.strip():
            continue

        if in_material_section:

            if re.match(r"Item\s+\d+", line):
                if current_item:
                    current_items.append(current_item)
                current_item = {}
                continue

            if line.strip().upper() == "TOTAL SUMMARY":
                if current_item:
                    current_items.append(current_item)
                    current_item = None
                in_total_summary = True
                data[current_section]["TOTAL SUMMARY"] = {}
                continue

            if current_item is not None:
                kv = re.match(r"\s*(.+?)\s*:\s*(.+)", line)
                if kv:
                    key = kv.group(1).strip()
                    value = kv.group(2).strip()
                    current_item[key] = value
                continue

            if in_total_summary:
                kv = re.match(r"\s*(.+?)\s*:\s*(.+)", line)
                if kv:
                    key = kv.group(1).strip()
                    value = kv.group(2).strip()
                    data[current_section]["TOTAL SUMMARY"][key] = value
                continue

        kv = re.match(r"\s*(.+?)\s*:\s*(.+)", line)

        if kv:
            key = kv.group(1).strip()
            value = kv.group(2).strip()
            data[current_section][key] = value

    if current_item:
        current_items.append(current_item)

    if current_section and current_items:
        data[current_section]["Items"] = current_items

    with open(json_file_path, "w", encoding="utf-8") as jf:
        json.dump(data, jf, indent=4)

    print(f"✅ JSON generated at: {json_file_path}")

    return json_file_path


# ------------------------------------------
# PROCESS SINGLE INVOICE
# ------------------------------------------

def process_invoice(invoice_path):

    if invoice_path.lower().endswith((".jpg", ".jpeg", ".png")):
        raw_text = extract_text_from_image(invoice_path)

    elif invoice_path.lower().endswith(".pdf"):
        raw_text = extract_text_from_pdf(invoice_path)

    else:
        raise ValueError("Unsupported file format")

    final_output = (
        get_company_details()
        + extract_invoice_details(raw_text)
        + extract_transportation_details()
        + extract_billing_details(raw_text)
        + extract_material_details(raw_text)
        + extract_bank_details(raw_text)
        + extract_amount_details(raw_text)
    )

    with open(TEXT_OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(final_output)

    print("✅ Text extraction complete")

    return TEXT_OUTPUT_FILE


# ------------------------------------------
# FIND SINGLE INVOICE (IMAGE PRIORITY)
# ------------------------------------------

def get_invoice_file():

    files = os.listdir(INPUT_FOLDER)

    images = [f for f in files if f.lower().endswith((".png", ".jpg", ".jpeg"))]
    pdfs = [f for f in files if f.lower().endswith(".pdf")]

    if images:
        return os.path.join(INPUT_FOLDER, images[0])

    if pdfs:
        return os.path.join(INPUT_FOLDER, pdfs[0])

    raise FileNotFoundError("No invoice found")


# ------------------------------------------
# MAIN PROCESSOR
# ------------------------------------------

def run_logoline_processor():

    invoice_path = get_invoice_file()

    print("📄 Processing:", invoice_path)

    txt_file = process_invoice(invoice_path)

    json_file = convert_text_to_json(txt_file)

    print("✅ Processing completed")

    return json_file




# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    run_logoline_processor()