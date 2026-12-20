"""Validate eval/test_set.json against chunks_all.json and print each answerable question next to its expected chunk."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
with open(ROOT / "eval" / "test_set.json", encoding="utf-8") as f:
    tests = json.load(f)
with open(ROOT / "data" / "processed" / "chunks_all.json", encoding="utf-8") as f:
    chunks = json.load(f)
by_id = {c["chunk_id"]: c for c in chunks}

print(f"Questions: {len(tests)}  ->  {dict(Counter(t['type'] for t in tests))}")
ids = [t["id"] for t in tests]
print(f"Duplicate test ids: {sorted({i for i in ids if ids.count(i) > 1})}")

bad = [(t["id"], cid) for t in tests for cid in t["expected_chunks"] if cid not in by_id]
print(f"Expected chunk ids that do not exist in chunks_all.json: {bad}")

print("\n--- Answerable: question vs the start of its expected chunk ---")
for t in tests:
    if t["type"] != "answerable":
        continue
    for cid in t["expected_chunks"]:
        c = by_id.get(cid)
        if c is None:
            continue
        text = re.sub(r"\s+", " ", c["text"]).strip()
        print(f"\n{t['id']} [{t['source_note'] or '-'}] Q: {t['question']}")
        print(f"     -> {cid} (pdf p.{c['start_page']}-{c['end_page']}): {text[:110]}")