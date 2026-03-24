TEXT OCR INVOICE PROCESSING SYSTEM – HANDOVER DOCUMENT

1. PROJECT PURPOSE
This system extracts data from invoice images/PDFs using OCR and converts them into:
- Text (readable format)
- JSON (structured format)

--------------------------------------------------

2. PROJECT STRUCTURE

project-root/
│
├── invoices/    → Input files (company-wise folders)
├── processor/   → OCR + extraction logic (per company)
├── output/      → Generated results

--------------------------------------------------

3. INPUT (invoices/)

- Contains company-wise folders
- Each folder has invoice files (jpg, png, pdf)

Example:
invoices/
  ├── Logoline/
  │     ├── inv1.jpg
  │     ├── inv2.pdf

--------------------------------------------------

4. PROCESSOR (processor/)

- Each company has its own processor file
- No main processor file (each runs independently)

Example:
processor/
  ├── logoline_processor.py
  ├── miracle_processor.py

Each processor contains:
1. OCR Function → Converts file to text
2. Extract Function → Extracts structured data
3. Processing Logic → Loops through invoices and processes them

Flow:
File → OCR → Raw Text → Data Extraction → Save Output

--------------------------------------------------

5. OUTPUT (output/)

- Same structure as invoices/
- Two types of output:

1. output.txt
   - Readable extracted data
   - Overwritten every run

2. JSON files
   - One file per invoice
   - Not overwritten

Example:
output/
  ├── Logoline/
  │     ├── output.txt
  │     ├── inv1.json

--------------------------------------------------

6. WORKING FLOW

1. Add invoices → invoices/<company>/
2. Run specific processor file

Example:
python processor/logoline_processor.py

3. Processor will:
   - Read all files from its company folder
   - Perform OCR
   - Extract data
   - Save output in output/<company>/

--------------------------------------------------

7. IMPORTANT CHANGE (NO MAIN FILE)

- There is NO central main.py or main_processor
- Each processor works independently
- You must run processor file manually for each company

--------------------------------------------------

8. ADDING NEW COMPANY

1. Create folder:
   invoices/NewCompany/

2. Create processor:
   processor/newcompany_processor.py

3. Write logic similar to other processors

4. Run manually:
   python processor/newcompany_processor.py

--------------------------------------------------

9. RUN PROJECT

Install dependencies:
pip install pytesseract opencv-python pdf2image

Run example:
python processor/<company>_processor.py

--------------------------------------------------

10. KEY POINTS

- invoices = input
- processor = logic (per company)
- output = result
- No main controller file
- Each processor runs separately
- JSON is permanent, text is overwritten

--------------------------------------------------