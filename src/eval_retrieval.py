"""
Retrieval evaluation on eval/test_set.json using the merged corpus.

- hit@k for dense, BM25 and hybrid (RRF, c=60, pool=20) on the answerable questions
- top-1 dense score for every question
- threshold sweep: answerable kept vs out-of-scope refused
Standalone: does not import the earlier search scripts.
"""
import json
import re
import sys
from pathlib import Path

import faiss
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
MODEL_NAME = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
RRF_C = 60
POOL = 20
KS = (1, 3, 5)
NOT_FOUND = 999

STOP = {
    "the", "a", "an", "of", "to", "in", "on", "for", "is", "are", "be", "by", "and", "or", "as",
    "at", "it", "its", "this", "that", "what", "which", "who", "how", "can", "i", "my", "do",
    "does", "will", "with", "from", "any", "if", "there",
}


def tokenize(text: str):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP]


def rank_of(order, expected_ids, chunks):
    """1-based rank of the best-placed expected chunk in `order` (list of row numbers)."""
    best = NOT_FOUND
    for pos, row in enumerate(order, start=1):
        if chunks[row]["chunk_id"] in expected_ids:
            best = min(best, pos)
    return best


def main() -> None:
    with open(ROOT / "eval" / "test_set.json", encoding="utf-8") as f:
        tests = json.load(f)
    with open(ROOT / "data" / "processed" / "chunks_all.json", encoding="utf-8") as f:
        chunks = json.load(f)
    index = faiss.read_index(str(ROOT / "data" / "index" / "faiss_all.index"))
    n = len(chunks)
    print(f"Chunks: {n}; index vectors: {index.ntotal}")

    model = SentenceTransformer(MODEL_NAME)
    bm25 = BM25Okapi([tokenize(c["text"]) for c in chunks])

    rows = []
    for t in tests:
        q = t["question"]
        qv = model.encode([QUERY_PREFIX + q], normalize_embeddings=True).astype("float32")
        scores, idx = index.search(qv, n)
        dense_order = [int(i) for i in idx[0]]
        top1 = float(scores[0][0])

        bm_scores = bm25.get_scores(tokenize(q))
        bm_order = [int(i) for i in np.argsort(-bm_scores)]

        rrf = {}
        for order in (dense_order[:POOL], bm_order[:POOL]):
            for rank, row in enumerate(order, start=1):
                rrf[row] = rrf.get(row, 0.0) + 1.0 / (RRF_C + rank)
        hybrid_order = [r for r, _ in sorted(rrf.items(), key=lambda kv: -kv[1])]

        row = {
            "t": t,
            "top1": top1,
            "top1_chunk": chunks[dense_order[0]]["chunk_id"],
        }
        if t["type"] == "answerable":
            exp = set(t["expected_chunks"])
            row["dense"] = rank_of(dense_order, exp, chunks)
            row["bm25"] = rank_of(bm_order, exp, chunks)
            row["hybrid"] = rank_of(hybrid_order, exp, chunks)
        rows.append(row)

    ans = [r for r in rows if r["t"]["type"] == "answerable"]
    oos = [r for r in rows if r["t"]["type"] == "out_of_scope"]

    def show(rank):
        return "miss" if rank == NOT_FOUND else str(rank)

    print("\n--- Answerable: rank of expected chunk (lower is better), top-1 dense score ---")
    print("id   | dense | bm25 | hybrid | top1 dense | top-1 dense chunk | note")
    for r in ans:
        print(
            f"{r['t']['id']:4} | {show(r['dense']):5} | {show(r['bm25']):4} | {show(r['hybrid']):6} | "
            f"{r['top1']:.3f}      | {r['top1_chunk']:17} | {r['t']['source_note'] or '-'}"
        )

    print("\n--- hit@k over answerable questions ---")
    print("method | " + " | ".join(f"hit@{k}" for k in KS))
    for m in ("dense", "bm25", "hybrid"):
        cells = [f"{sum(1 for r in ans if r[m] <= k)}/{len(ans)}" for k in KS]
        print(f"{m:6} | " + " | ".join(f"{c:>5}" for c in cells))

    print("\n--- Out-of-scope: top-1 dense score ---")
    for r in sorted(oos, key=lambda r: -r["top1"]):
        print(f"{r['t']['id']:4} | {r['top1']:.3f} | {r['top1_chunk']:15} | {r['t']['source_note']:28} | {r['t']['question'][:55]}")

    a_scores = sorted(r["top1"] for r in ans)
    o_scores = sorted(r["top1"] for r in oos)
    print(f"\nAnswerable top-1 dense: min {a_scores[0]:.3f}, max {a_scores[-1]:.3f}")
    print(f"Out-of-scope top-1 dense: min {o_scores[0]:.3f}, max {o_scores[-1]:.3f}")
    print(f"Lowest 3 answerable: {[(r['t']['id'], round(r['top1'], 3)) for r in sorted(ans, key=lambda r: r['top1'])[:3]]}")

    print("\n--- Threshold sweep on top-1 dense score (answer only if score >= threshold) ---")
    print("threshold | answerable kept | out-of-scope refused | overall correct")
    for th in np.arange(0.50, 0.861, 0.02):
        kept = sum(1 for r in ans if r["top1"] >= th)
        refused = sum(1 for r in oos if r["top1"] < th)
        print(f"{th:.2f}      | {kept:2}/{len(ans)}           | {refused}/{len(oos)}                  | {(kept + refused)}/{len(rows)}")


if __name__ == "__main__":
    main()