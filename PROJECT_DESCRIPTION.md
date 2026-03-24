# Text-OCR Project Description (Updated)

## Overview
The Text-OCR project automates OCR-based extraction of structured data from company-specific invoice images/PDFs. 


## How It Works (Simple)
1. Put invoice JPG/PDF → invoices/[company]/
2. Run: python processor/[company]_processor.py
3. Get: output/[company]/demo_text.txt (raw) + [invoice].json (structured)


**Tech Stack**: Tesseract OCR, pdf2image, OpenCV (preprocessing), regex parsing.


## Directory Structure
```
Text_OCR/
├── invoices/[company]/          # JPG/PDF inputs (prioritizes images > PDF)
├── processor/[company]_processor.py  # Company-specific OCR logic
├── output/[company]/            # .txt (overwrite), [invoice].json
├── extract/                     # Related extraction utils
├── requirements.txt
├── PROJECT_DESCRIPTION.md       # This file
└── README.md
```


## Processors Analyzed
All processors follow this **common pattern**:
```
1. load_image() / ocr_*() → Tesseract OCR (images/PDF first page, DPI=300)
2. normalize_text() → Clean OCR noise
3. format_*_details() → Company-specific regex parsing to sections
4. Save formatted .txt (demo_text.txt, overwrites)
5. convert_text_to_json() → Parse sections → [invoice].json
6. run_ocr(file_path) → Flask entrypoint (unused now)
```


### Detailed Processor Breakdown
### suryajyoti_processor.py
| Function | Does |
|----------|------|
| `load_image()` | PDF→img or load JPG (OpenCV) |
| `normalize_multifield_lines()` | Split \| lines |
| `format_company_details()` | Extract GST/PAN/Addr (static+regex) |
| `format_invoice_details()` | Inv#/Date/IRN/Ack (global regex) |
| `format_*_to_details()` | Billed/Shipped (column split) |
| `format_material_details()` | Table rows by item code |
| `format_banking_details()` | Bank/A/C/IFSC (robust nums) |
| `format_amount_details()` | Tax/Freight/Discounts (patterns) |
| `process_invoice()` | Find file → OCR → JSON |


### miracle_processor.py
| Function | Does |
|----------|------|
| `ocr_image/pdf_first_page()` | PIL+Tesseract |
| `normalize_text()` | 10+ OCR fixes |
| `format_company_details()` | Static Miracle data |
| `format_invoice_details()` | Inv#/Date (pattern) |
| `format_*_details()` | Transport/Billing/Material/Bank/Amount (block regex) |
| `process_miracle_invoice()` | Find→OCR→sections→JSON |


### homeinterior_processor.py
| Function | Does |
|----------|------|
| `preprocess_image()` | Adaptive thresh (OpenCV) |
| `extract_*()` | Multi-page PDF support |
| `format_*_details()` | 7 sections: Company/Billing/Inv/Transport/Material/Bank/Amount |
| `process_invoice()` | Image priority → full pipeline |


### chartered_processor.py
| Function | Does |
|----------|------|
| `ocr_*()` | PIL full PDF |
| `format_*_details()` | 7 sections: Company/eInv/Billing/Material/Bank/Totals |
| `process_invoice()` | e-Invoice specialist (IRN/Ack) |
**Other 5 processors**: Same pattern (anubha, colourtex, logoline, technocore, vivekline).



## Common Code Patterns

```python
# 1. OCR Entry
def load_image/pdf2image → cv2/pytesseract PSM6

# 2. Section Formatters
def format_*_details(lines/text):  # Regex + keyword triggers
    return ["Key: Value"] lines

# 3. JSON Converter
Parse sections → {SECTION: {key:val} or [items]}

# 4. Entry Points
def process_invoice(): find_file → extract → json
def run_ocr(path): extract → return dict  # Flask legacy
```


## Usage
```bash
cd Text_OCR
python processor/suryajyoti_processor.py  # Auto-find/process invoices/suryajyoti/
# → output/suryajyoti/INVOICE.json + demo_text.txt
```


## Add New Company
1. Copy any `_processor.py`
2. Edit `format_*()` regexes for layout
3. Add `invoices/newcompany/invoice.jpg`
4. Run!
