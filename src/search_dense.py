import json
from pathlib import Path

import faiss
from sentence_transformers import SentenceTransformer

CHUNKS_PATH = Path("data/processed/chunks.json")
INDEX_PATH = Path("data/processed/faiss.index")
MODEL_NAME = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

chunks = json.loads(CHUNKS_PATH.read_text(encoding="utf-8"))
index = faiss.read_index(str(INDEX_PATH))
model = SentenceTransformer(MODEL_NAME)


def search(question, k=5):
    q = model.encode(
        [QUERY_PREFIX + question],
        normalize_embeddings=True,
    ).astype("float32")
    scores, ids = index.search(q, k)
    results = []
    for score, row in zip(scores[0], ids[0]):
        c = chunks[int(row)]
        results.append((float(score), int(row), c))
    return results


def show(question):
    print("\nQUESTION:", question)
    for score, row, c in search(question):
        print(
            f"  {score:.3f}  row {row:3d}  {c['chunk_id']}  "
            f"pages {c['start_page']}-{c['end_page']}  "
            f"{c['text'][:70]!r}"
        )


if __name__ == "__main__":
    show("What changes were introduced for amendment of GST registration?")
    show("How do I make paneer butter masala?")