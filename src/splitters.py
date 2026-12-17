import re
from pathlib import Path
from loader import load_pages

Q_RE = re.compile(r"^Q\.?\s*(\d+)\.?\s", re.MULTILINE)

def split_marked(pages, first=37, last=47):
    text, starts = "", []
    for p in pages:
        if first <= p["page"] <= last:
            starts.append((len(text), p["page"]))
            text += p["text"] + "\n"

    def page_of(pos):
        pg = starts[0][1]
        for off, page in starts:
            if off <= pos:
                pg = page
            else:
                break
        return pg

    ms = list(Q_RE.finditer(text))
    out = []
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
        out.append({
            "q_no": int(m.group(1)),
            "start_page": page_of(m.start()),
            "end_page": page_of(end - 1),
            "text": text[m.start():end].strip(),
        })
    return out
NUM_RE = re.compile(r"^[ \t]*(\d+)\.[ \t]*(?=[A-Za-z(])", re.MULTILINE)

def split_numbered(pages, first=32, last=36):
    text, starts = "", []
    for p in pages:
        if first <= p["page"] <= last:
            starts.append((len(text), p["page"]))
            text += p["text"] + "\n"

    def page_of(pos):
        pg = starts[0][1]
        for off, page in starts:
            if off <= pos:
                pg = page
            else:
                break
        return pg

    accepted, rejected, expected = [], [], 1
    for m in NUM_RE.finditer(text):
        n = int(m.group(1))
        if n == expected:
            accepted.append(m)
            expected += 1
        else:
            rejected.append((n, page_of(m.start()), text[m.start():m.start() + 50]))

    out = []
    for i, m in enumerate(accepted):
        end = accepted[i + 1].start() if i + 1 < len(accepted) else len(text)
        out.append({
            "q_no": int(m.group(1)),
            "start_page": page_of(m.start()),
            "end_page": page_of(end - 1),
            "text": text[m.start():end].strip(),
        })
    return out, rejected

CAND_RE = re.compile(r"^[ \t]*(\d+)\.[ \t]*(?=[A-Za-z(])", re.MULTILINE)

HEAD_RE = re.compile(r"^[ \t]*FAQs?\b", re.MULTILINE)

def split_table(pages, first=1, last=31):
    text, starts = "", []
    for p in pages:
        if first <= p["page"] <= last:
            starts.append((len(text), p["page"]))
            text += p["text"] + "\n"

    def page_of(pos):
        pg = starts[0][1]
        for off, page in starts:
            if off <= pos:
                pg = page
            else:
                break
        return pg

    head_pos = [h.start() for h in HEAD_RE.finditer(text)]
    cands = list(CAND_RE.finditer(text))
    accepted, rejected = [], []
    expected, section, prev_pos = 1, 1, 0
    for i, m in enumerate(cands):
        n = int(m.group(1))
        seg_end = cands[i + 1].start() if i + 1 < len(cands) else len(text)
        has_q = "?" in text[m.start():seg_end]
        pending = any(prev_pos <= h < m.start() for h in head_pos)
        prev_pos = m.start()
        if has_q and expected <= n <= expected + 2:
            accepted.append((m, section))
            expected = n + 1
        elif has_q and (pending or (n == 1 and expected > 1)):
            section += 1
            accepted.append((m, section))
            expected = n + 1
        else:
            rejected.append((n, page_of(m.start()), text[m.start():m.start() + 40]))

    out = []
    for i, (m, sec) in enumerate(accepted):
        end = accepted[i + 1][0].start() if i + 1 < len(accepted) else len(text)
        out.append({
            "section": sec,
            "q_no": int(m.group(1)),
            "start_page": page_of(m.start()),
            "end_page": page_of(end - 1),
            "text": text[m.start():end].strip(),
        })
    return out, rejected
if __name__ == "__main__":
    pages = load_pages(Path("data/raw_pdfs/gst_57th-council-faq_2026-10-08.pdf"))
    chunks = split_marked(pages)
    print("COUNT:", len(chunks))
    print("q_no sequence:", [c["q_no"] for c in chunks])
    for c in chunks:
        if c["q_no"] == 17:
            print("\n--- Q17 last 250 chars ---")
            print(c["text"][-250:])
