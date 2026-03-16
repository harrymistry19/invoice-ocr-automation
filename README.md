# 🧾 Multi-Company Invoice OCR Automation

A Python based system that automatically detects the company from an invoice and extracts structured data using OCR.

This system supports multiple invoice formats and converts invoices into structured JSON data ready for ERP or accounting software integration.

---

# 🚀 Features

✔ Automatic company detection  
✔ OCR extraction from **PDF and Images**  
✔ Company-specific processors  
✔ Structured **JSON output generation**  
✔ Ready for **ERP integration**

---

# 🏢 Supported Companies

Currently supported invoice processors:

- Technocore
- Miracle Cooling Systems
- Chartered Information Systems
- Anubha Polyweaves
- Colourtex
- Home Interior
- Logoline
- Suryajyoti Cottex
- Vivekline Industries

Each company has its own custom processor for accurate data extraction.

---

# 🧠 How the System Works
Upload Invoice
↓
Main Processor
↓
Company Detection
↓
Company Processor
↓
OCR Extraction
↓
Structured JSON Output


---

# 📁 Project Structure
processor/
main_processor.py
technocore_processor.py
miracle_processor.py
...

invoices/
output/

requirements.txt
README.md


---

# 🛠 Technologies Used

- Python
- OpenCV
- Tesseract OCR
- pdf2image
- NumPy

---

# ⚙ Installation

Clone the repository:
git clone https://github.com/YOUR_USERNAME/invoice-ocr-automation.git


Install dependencies:
pip install -r requirements.txt


Install **Tesseract OCR**

https://github.com/tesseract-ocr/tesseract

---

# ▶ Run the Project
python processor/main_processor.py


Then enter invoice path.

Example:invoices/sample_invoice.pdf

---

# 📦 Output

The system generates structured JSON output:
output/company_name/invoice_number.json

Example:

```json
{
 "COMPANY DETAILS": {...},
 "INVOICE DETAILS": {...},
 "MATERIAL DETAILS": [...],
 "AMOUNT DETAILS": {...}
}

🔮 Future Improvements

ERP software integration

Automatic form filling from JSON

Faster company detection

AI based invoice understanding