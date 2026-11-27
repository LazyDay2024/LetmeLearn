from pypdf import PdfReader

def is_probably_text_pdf(text, min_length=100):
    return len(text.strip()) >= min_length

def extract_text_from_pdf(pdf_path):
    reader = PdfReader(pdf_path)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text

def process_pdf(pdf_path):
    extracted_text = extract_text_from_pdf(pdf_path)
    if is_probably_text_pdf(extracted_text):
        return {
            "mode": "text",
            "text": extracted_text
        }
    else:
        return {
            "mode": "unsupported_scanned_pdf",
            "text": ""
        }