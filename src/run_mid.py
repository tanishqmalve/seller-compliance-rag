from pathlib import Path
from loader import load_pages
from splitters import split_numbered

pages = load_pages(Path("data/raw_pdfs/gst_57th-council-faq_2026-10-08.pdf"))
chunks, rejected = split_numbered(pages)
print("COUNT:", len(chunks))
print("q_no sequence:", [c["q_no"] for c in chunks])
print("page ranges:", [(c["q_no"], c["start_page"], c["end_page"]) for c in chunks])
print("\nREJECTED:")
for r in rejected:
    print(r)
    