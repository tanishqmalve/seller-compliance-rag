import re
from pathlib import Path
from loader import load_pages

PDF = Path("data/raw_pdfs/gst_57th-council-faq_2026-10-08.pdf")
pattern = re.compile(r"^\d+\.\s", re.MULTILINE)

pages = load_pages(PDF)

matches = []  # (page, line)
for p in pages:
    for line in p["text"].splitlines():
        if pattern.match(line):
            matches.append((p["page"], line[:80]))

print("TOTAL MATCHES:", len(matches))
print("\nFIRST 30:")
for page, line in matches[:30]:
    print(f"p{page}: {line}")
print("\nLAST 15:")
for page, line in matches[-15:]:
    print(f"p{page}: {line}")

leftover = sum(1 for p in pages if "of 47" in p["text"])
print("\nPages still containing 'of 47':", leftover)