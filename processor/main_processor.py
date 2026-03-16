import os
import cv2
import pytesseract
import numpy as np
from pdf2image import convert_from_path

# ---------------------------------------------------------
# IMPORT PROCESSORS
# ---------------------------------------------------------

import suryajyoti_processor
import technocore_processor
import chartered_processor
import anubha_processor
import colourtex_processor
import homeinterior_processor
import logoline_processor
import miracle_processor
import vivekline_processor

# ---------------------------------------------------------
# TESSERACT CONFIG
# ---------------------------------------------------------

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


# ---------------------------------------------------------
# LOAD INVOICE FILE
# ---------------------------------------------------------

def load_invoice(file_path):

    if file_path.lower().endswith(".pdf"):

        pages = convert_from_path(file_path, dpi=200)

        image = np.array(pages[0])

        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

    else:

        image = cv2.imread(file_path)

    if image is None:
        raise Exception("Unable to read invoice")

    return image


# ---------------------------------------------------------
# DETECT COMPANY
# ---------------------------------------------------------
COMPANY_KEYWORDS = {

    "suryajyoti": ["suryajyoti"],

    "technocore": [
        "technocore",
        "techno core",
        "techno core logic"
    ],

    "chartered": ["chartered"],

    "anubha": ["anubha"],

    "colourtex": ["colourtex"],

    "homeinterior": [
        "home interior",
        "homeinterior"
    ],

    "logoline": ["logoline"],

    "miracle": [
        "miracle cooling",
        "miracle systems"
    ],

    # 🔥 ADD THIS
    "vivekline": [
        "vivekline",
        "vivekline industries"
    ]
}


def detect_company(invoice_path):

    image = load_invoice(invoice_path)

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    text = pytesseract.image_to_string(gray).lower()

    print("\n[INFO] Running company detection OCR...")

    for company, keywords in COMPANY_KEYWORDS.items():

        for keyword in keywords:

            if keyword in text:

                return company

    return None


# ---------------------------------------------------------
# PROCESSOR REGISTRY
# ---------------------------------------------------------

PROCESSOR_REGISTRY = {

    "suryajyoti": suryajyoti_processor.process_invoice,
    "technocore": technocore_processor.process_technocore,
    "chartered": chartered_processor.process_invoice,
    "anubha": anubha_processor.run_anubha_processor,
    "colourtex": colourtex_processor.run_colourtex_processor,
    "homeinterior": homeinterior_processor.process_invoice,
    "logoline": logoline_processor.process_invoice,
    "miracle": miracle_processor.process_miracle_invoice,
    "vivekline": vivekline_processor.process_vivekline_invoice
}


# ---------------------------------------------------------
# MAIN OCR PIPELINE
# ---------------------------------------------------------

def run_ocr_pipeline(invoice_path):

    print("\n🔎 Detecting company...")

    company = detect_company(invoice_path)

    if company is None:
        raise Exception("❌ Could not detect company")

    print(f"✅ Company detected → {company}")

    if company not in PROCESSOR_REGISTRY:
        raise Exception(f"❌ No processor registered for {company}")

    processor_function = PROCESSOR_REGISTRY[company]

    print("🚀 Running processor...")

    processor_function()

    print("✅ OCR Processing Completed")

    return company


# ---------------------------------------------------------
# TEST MODE
# ---------------------------------------------------------

if __name__ == "__main__":

    invoice_path = input("Enter invoice path: ").strip()

    if not os.path.exists(invoice_path):
        print("❌ File not found")
        exit()

    run_ocr_pipeline(invoice_path)