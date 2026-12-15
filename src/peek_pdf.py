from pypdf import PdfReader

reader = PdfReader("data/raw_pdfs/gst_57th-council-faq_2026-10-08.pdf")
print(reader.pages[19].extract_text())
