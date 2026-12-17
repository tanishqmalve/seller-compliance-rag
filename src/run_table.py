from pathlib import Path
from loader import load_pages
from splitters import split_table

pages = load_pages(Path("data/raw_pdfs/gst_57th-council-faq_2026-10-08.pdf"))
chunks, rejected = split_table(pages)
print("COUNT:", len(chunks))
secs = {}
for c in chunks:
    secs.setdefault(c["section"], []).append(c["q_no"])
for s, nums in secs.items():
    print(f"section {s}: {nums}")
print("\nREJECTED count:", len(rejected))
for r in rejected[:15]:
    print(r)