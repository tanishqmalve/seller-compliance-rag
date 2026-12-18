import json
from pathlib import Path
from loader import load_pages
from splitters import split_table, split_numbered, split_marked

PDF = Path("data/raw_pdfs/gst_57th-council-faq_2026-10-08.pdf")
DOC = {
    "doc_id": "gst57",
    "doc_title": "GST 57th Council FAQ",
    "doc_date": "2026-10-08",
    "source_file": PDF.name,
}

pages = load_pages(PDF)
table, _ = split_table(pages)
numbered, _ = split_numbered(pages)
marked = split_marked(pages)

chunks = []

def add(zone, items, sec_fn):
    for c in items:
        sec = sec_fn(c)
        chunks.append({
            **DOC,
            "chunk_id": f"gst57-{sec}-Q{c['q_no']}",
            "zone": zone,
            "section": sec,
            "q_no": c["q_no"],
            "start_page": c["start_page"],
            "end_page": c["end_page"],
            "text": c["text"],
        })

add("table", table, lambda c: f"T{c['section']}")
add("numbered", numbered, lambda c: "N1")
add("marked", marked, lambda c: "M1")

ids = [c["chunk_id"] for c in chunks]
print("TOTAL:", len(chunks), "| unique ids:", len(set(ids)))
for z in ("table", "numbered", "marked"):
    print(z, sum(1 for c in chunks if c["zone"] == z))
print("page range:", min(c["start_page"] for c in chunks), "-", max(c["end_page"] for c in chunks))
print("shortest chunk chars:", min(len(c["text"]) for c in chunks))

Path("data/processed").mkdir(parents=True, exist_ok=True)
Path("data/processed/chunks.json").write_text(
    json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8"
)
print("saved data/processed/chunks.json")