📄 Invoice OCR & Processing System
A robust end-to-end invoice processing pipeline that extracts structured data from invoice images and PDFs using OCR, converts it into JSON, and stores it safely in a database with strong validation and deduplication mechanisms.

🚀 Project Overview
This system performs:
Image / PDF → OCR → Structured Text → JSON → Database Storage

It supports multiple invoice templates and ensures data integrity, duplicate prevention, and safe reprocessing.

🏗️ System Architecture
1️⃣ Input Handling
Supports .jpg, .jpeg, .png, .pdf
Processes invoices folder-wise (company-based)

2️⃣ OCR Processing
Image preprocessing (grayscale, thresholding)
Tesseract OCR extraction
Template-aware section formatting

3️⃣ JSON Conversion
Section-wise structured parsing
Material items handled as structured lists
Dynamic file generation per invoice

4️⃣ Database Storage (SQLite)
Company-based invoice storage
Full JSON stored in json_data
Metadata tracking enabled
🔒 Data Integrity & Safety Features

✅ Invoice Normalization
Canonical invoice number formatting
Prevents duplicates due to OCR formatting variations

✅ Hash-Based Deduplication
SHA-256 hash of full JSON

Exact duplicate invoices are skipped
✅ UPSERT Logic

UNIQUE(company_id, invoice_no)
Safe reprocessing
No duplicate rows

✅ Required Field Validation
Mandatory fields:
Invoice Number
Invoice Date
Total Amount
If missing → invoice marked as FAILED_OCR

✅ Reprocessing Protection
Detects total amount mismatch
Flags invoice as REVIEW_REQUIRED

📊 Database Schema
Companies Table
id
name

Invoices Table
company_id
invoice_no
invoice_date
total_amount
json_data
invoice_hash
status
error_message
processed_at

🏷️ Invoice Status Types
Status	Meaning
SUCCESS	Invoice processed correctly
FAILED_OCR	Required data missing
REVIEW_REQUIRED	Data mismatch detected

🧪 Tested Edge Cases
Same invoice via JPG & PDF
Same invoice with different filenames
Low-quality WhatsApp images
Missing total amount
Multiple batch processing
Re-running pipeline multiple times
All handled safely without data corruption.

📂 Project Structure
Text_OCR/
│
├── invoices/
├── output/
├── db/
├── process_invoice.py
├── extract_text.py
├── extract_home.py
├── text_to_json.py
├── text_to_json_home.py
├── query_sections2.py

▶️ How to Run
python process_invoice.py
python query_sections2.py

🎯 Key Achievements
Production-grade OCR pipeline
Strong duplicate prevention
Safe batch processing
Structured JSON exports
Audit-ready database tracking
Reprocessing-safe design

🔮 Future Improvements
OCR confidence scoring
Retry logic for failed invoices
Web dashboard (Streamlit)
Analytics & reporting
Template auto-detection
API integration (FastAPI)

👨‍💻 Author
Developed as part of a structured OCR automation and invoice management system.