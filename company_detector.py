import os
import re
import pytesseract
from pdf2image import convert_from_path


# 🔥 Define company detection keywords
COMPANY_KEYWORDS = {
    "technocore": [
        "techno core",
        "techno core logic",
        "technocore"
    ],
    "miracle": [
        "miracle cooling",
        "miracle systems"
    ],
    "chartered": [
        "chartered"
    ],
    "logoline_erp": [
        "logoline"
    ],
    "home_interior": [
        "home interior"
    ],
    "suryajyoti": [
        "suryajyoti"
    ]
}


def extract_text_from_pdf(pdf_path):
    pages = convert_from_path(pdf_path, dpi=300)
    full_text = ""

    for page in pages:
        text = pytesseract.image_to_string(page)
        full_text += text + "\n"

    return full_text.lower()


def detect_company(pdf_path):
    try:
        text = extract_text_from_pdf(pdf_path)

        print("🔍 Scanning text snippet:")
        print(text[:300])  # preview first 300 chars

        for company_key, keywords in COMPANY_KEYWORDS.items():
            for keyword in keywords:
                if keyword.lower() in text:
                    return company_key

        return None

    except Exception as e:
        print("❌ Detection error:", e)
        return None