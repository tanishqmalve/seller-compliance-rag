"""
Merge the two chunk files, embed everything with bge-small, build a FAISS index.

Reads : data/processed/chunks.json       (57th Council FAQ, 145 chunks)
        data/processed/chunks_tcs.json   (2018 TCS FAQ, 31 chunks)
Writes: data/processed/chunks_all.json   (57th chunks first, then TCS; row n = embedding n)
        data/processed/embeddings_all.npy
        data/index/faiss_all.index
Then runs 4 sanity queries (dense only).
"""
import json
import sys
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
CHUNKS_57 = ROOT / "data" / "processed" / "chunks.json"
CHUNKS_TCS = ROOT / "data" / "processed" / "chunks_tcs.json"
OUT_CHUNKS = ROOT / "data" / "processed" / "chunks_all.json"
OUT_EMB = ROOT / "data" / "processed" / "embeddings_all.npy"
OUT_INDEX = ROOT / "data" / "index" / "faiss_all.index"

MODEL_NAME = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

TEST_QUERIES = [
    "What did the Council recommend about the GST rate on ready-to-eat food?",
    "What is the rate of TCS that an e-commerce operator collects?",
    "Within what time must TCS be remitted to the government?",
    "What is the price of paneer in Mumbai?",
]


def main() -> None:
    with open(CHUNKS_57, encoding="utf-8") as f:
        c57 = json.load(f)
    with open(CHUNKS_TCS, encoding="utf-8") as f:
        ctcs = json.load(f)
    print(f"Loaded {len(c57)} chunks (57th FAQ) + {len(ctcs)} chunks (TCS FAQ)")

    chunks = c57 + ctcs  # 57th first, TCS after: row n of the embeddings = chunks[n]
    for c in chunks:
        c.setdefault("printed_start_page", None)
        c.setdefault("printed_end_page", None)

    ids = [c["chunk_id"] for c in chunks]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    print(f"Total chunks: {len(chunks)}; duplicate chunk_ids: {dupes}")
    if dupes:
        print("Stopping: chunk_ids must be unique.")
        return
    empty = [c["chunk_id"] for c in chunks if not c["text"].strip()]
    print(f"Chunks with empty text: {empty}")

    OUT_CHUNKS.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_CHUNKS, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    print(f"\nLoading model {MODEL_NAME} ...")
    model = SentenceTransformer(MODEL_NAME)
    emb = model.encode(
        [c["text"] for c in chunks],
        batch_size=32,
        normalize_embeddings=True,
        show_progress_bar=True,
    ).astype("float32")
    print(f"Embeddings shape: {emb.shape}")
    norms = np.linalg.norm(emb, axis=1)
    print(f"Norm min/max (should be about 1.0): {norms.min():.4f} / {norms.max():.4f}")
    np.save(OUT_EMB, emb)

    index = faiss.IndexFlatIP(emb.shape[1])
    index.add(emb)
    OUT_INDEX.parent.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(OUT_INDEX))
    print(f"FAISS index: {index.ntotal} vectors, saved to {OUT_INDEX}")

    # Page spot-check: one chunk from each document
    for c in (c57[0], ctcs[3]):
        print(
            f"\nSpot-check {c['chunk_id']}: PDF pages {c['start_page']}-{c['end_page']}, "
            f"printed {c['printed_start_page']}-{c['printed_end_page']}"
        )
        print(f"   {c['text'][:100]!r}")

    # Sanity queries (dense only)
    print("\n--- Sanity queries (dense scores) ---")
    for q in TEST_QUERIES:
        qv = model.encode([QUERY_PREFIX + q], normalize_embeddings=True).astype("float32")
        scores, idx = index.search(qv, 3)
        print(f"\nQ: {q}")
        for s, i in zip(scores[0], idx[0]):
            c = chunks[i]
            print(f"   {s:.3f}  {c['chunk_id']:14} ({c['doc_id']})  {c['text'][:60]!r}")


if __name__ == "__main__":
    main()