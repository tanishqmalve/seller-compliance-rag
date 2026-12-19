import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi

CHUNKS_PATH = Path("data/processed/chunks.json")

chunks = json.loads(CHUNKS_PATH.read_text(encoding="utf-8"))


def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


corpus_tokens = [tokenize(c["text"]) for c in chunks]
bm25 = BM25Okapi(corpus_tokens)


def search(question, k=5):
    scores = bm25.get_scores(tokenize(question))
    order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
    return [(float(scores[i]), i, chunks[i]) for i in order]


def show(question):
    print("\nQUESTION:", question)
    for score, row, c in search(question):
        print(
            f"  {score:6.2f}  row {row:3d}  {c['chunk_id']}  "
            f"pages {c['start_page']}-{c['end_page']}  "
            f"{c['text'][:70]!r}"
        )


if __name__ == "__main__":
    show("What changes were introduced for amendment of GST registration?")
    show("How do I make paneer butter masala?")