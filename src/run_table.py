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

for s, nums in secs.items():
    for a, b in zip(nums, nums[1:]):
        if b != a + 1:
            print(f"GAP in section {s}: {a} -> {b}")

print("\nREJECTED count:", len(rejected))
for r in rejected[:15]:
    print(r)

big = sorted(chunks, key=lambda c: len(c["text"]), reverse=True)[:3]
print("\nBIGGEST:", [(c["section"], c["q_no"], c["start_page"], c["end_page"], len(c["text"])) for c in big])