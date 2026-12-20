"""
Split the 2018 GST Council Law Committee "FAQs on TCS" PDF into one chunk per question (v2).

Changes from v1:
- PDF page 1 is a cover page with no footer, so printed "Page N of 11" = PDF page N+1.
  start_page/end_page stay PDF pages (what a PDF viewer shows). The printed label is read
  from each page's footer and stored as printed_start_page / printed_end_page.
- Trailing "****" at the end of the last chunk is trimmed.

Rules:
- Drop "Page X of N" footer lines (but remember the number printed on each page).
- A line like "12. text..." starts a new question ONLY if the number is the expected
  next one (last + 1), or it is the known duplicate "11" (allowed once more).
- Everything else is text of the current chunk (this also covers text running across a page break).
- Anything before question 1 (cover page, title, table header) is dropped and reported.

Output: data/processed/chunks_tcs.json
"""
import json
import re
import sys
from pathlib import Path

from pypdf import PdfReader

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
PDF_PATH = ROOT / "data" / "raw_pdfs" / "gst_tcs-faq_2018-11-30.pdf"
OUT_PATH = ROOT / "data" / "processed" / "chunks_tcs.json"

DOC_ID = "gst-tcs-faq-2018"
DOC_TITLE = "Frequently Asked Questions on TCS (GST Council Law Committee, updated 30.11.2018)"
DOC_DATE = "2018-11-30"
SOURCE_FILE = PDF_PATH.name
EXPECTED_PDF_PAGES = 12  # 1 cover page + 11 printed pages
LAST_Q = 30
DUPLICATED_NUMBERS = {11}  # the source numbers two different questions "11"

PAGE_FOOTER = re.compile(r"^\s*Page\s+(\d+)\s+of\s+(\d+)\s*$", re.IGNORECASE)
# "12. text", but not "0.5%" or "1.5 lakh" (digit right after the dot is rejected)
NUMBERED = re.compile(r"^\s*(\d{1,2})\.(?!\d)\s*(.*)$")


def clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\?(?=[A-Za-z])", "? ", text)  # "operator?As per" -> "operator? As per"
    text = re.sub(r"\b([eE])-\s+([cC]ommerce)", r"\1-\2", text)  # "e- Commerce" -> "e-Commerce"
    text = re.sub(r"\s*\*+\s*$", "", text)  # trailing "*****" line
    return text


def main() -> None:
    if not PDF_PATH.exists():
        print(f"PDF not found: {PDF_PATH}")
        return

    reader = PdfReader(str(PDF_PATH))
    n_pages = len(reader.pages)
    print(f"Pages in PDF: {n_pages} (expected {EXPECTED_PDF_PAGES})")

    # 1) Collect (page_no, line) pairs, footers removed; remember each page's printed number
    printed_label = {}
    lines = []
    for page_no, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        for raw in text.splitlines():
            line = raw.strip()
            if not line:
                continue
            fm = PAGE_FOOTER.match(line)
            if fm:
                printed_label[page_no] = int(fm.group(1))
                continue
            lines.append((page_no, line))

    # 2) Walk the lines; a numbered line starts a new chunk only if the number is expected
    raw_chunks = []
    current = None
    last = 0
    dup_used = set()
    rejected = []
    preamble = []

    for page_no, line in lines:
        m = NUMBERED.match(line)
        accept = False
        if m:
            n = int(m.group(1))
            if n <= LAST_Q and n == last + 1:
                accept = True
            elif n == last and n in DUPLICATED_NUMBERS and n not in dup_used:
                accept = True
                dup_used.add(n)
            else:
                rejected.append((page_no, line[:80]))

        if accept:
            if current is not None:
                raw_chunks.append(current)
            first_text = m.group(2)
            current = {
                "q_no": n,
                "start_page": page_no,
                "end_page": page_no,
                "lines": [first_text] if first_text else [],
            }
            last = n
        elif current is None:
            preamble.append((page_no, line))
        else:
            current["lines"].append(line)
            current["end_page"] = page_no

    if current is not None:
        raw_chunks.append(current)

    # 3) Build final chunks with unique ids (11 appears twice -> Q11a, Q11b)
    seen = {}
    chunks = []
    for rc in raw_chunks:
        q = rc["q_no"]
        seen[q] = seen.get(q, 0) + 1
        if q in DUPLICATED_NUMBERS:
            suffix = "a" if seen[q] == 1 else "b"
            chunk_id = f"tcs-Q{q}{suffix}"
        else:
            chunk_id = f"tcs-Q{q}"
        chunks.append(
            {
                "doc_id": DOC_ID,
                "doc_title": DOC_TITLE,
                "doc_date": DOC_DATE,
                "source_file": SOURCE_FILE,
                "chunk_id": chunk_id,
                "zone": "tcs-faq",
                "section": "FAQs on TCS",
                "q_no": q,
                "start_page": rc["start_page"],
                "end_page": rc["end_page"],
                "printed_start_page": printed_label.get(rc["start_page"]),
                "printed_end_page": printed_label.get(rc["end_page"]),
                "text": clean_text(" ".join(rc["lines"])),
            }
        )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    # 4) Report
    print(f"\nWrote {len(chunks)} chunks to {OUT_PATH}")
    print(f"Preamble lines dropped before Q1: {len(preamble)} (on PDF pages {sorted({p for p, _ in preamble})})")

    q_seq = [c["q_no"] for c in chunks]
    expected_seq = list(range(1, 12)) + [11] + list(range(12, LAST_Q + 1))
    print(f"Sequence matches 1..11,11,12..{LAST_Q}: {q_seq == expected_seq}")

    pages = [p for c in chunks for p in (c["start_page"], c["end_page"])]
    print(f"PDF page range covered: {min(pages)}-{max(pages)}")
    offsets = {pdf_p - lbl for pdf_p, lbl in printed_label.items()}
    print(f"Footer labels found on {len(printed_label)} pages; (PDF page - printed page) values: {offsets}")
    missing_label = [c["chunk_id"] for c in chunks if c["printed_start_page"] is None or c["printed_end_page"] is None]
    print(f"Chunks with a missing printed label: {missing_label}")

    spanning = [c["chunk_id"] for c in chunks if c["start_page"] != c["end_page"]]
    print(f"Chunks spanning two pages: {len(spanning)} -> {spanning}")
    print(f"Rejected numbered candidates: {len(rejected)}")
    for page_no, text in rejected:
        print(f"   p{page_no}: {text!r}")

    print("\nchunk_id | pdf pages | printed | chars | last 50 chars")
    for c in chunks:
        pg = f"{c['start_page']}-{c['end_page']}"
        pr = f"{c['printed_start_page']}-{c['printed_end_page']}"
        print(f"{c['chunk_id']:10} | {pg:5} | {pr:5} | {len(c['text']):5} | {c['text'][-50:]!r}")


if __name__ == "__main__":
    main()