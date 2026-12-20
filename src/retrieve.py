"""
Dense retrieval + the "Not found" decision.

The decision uses ONLY the top-1 dense (cosine) score, and it happens BEFORE any LLM call.
Run directly (python src/retrieve.py) to check refusal accuracy on the test set.
"""
import json
import sys

import faiss
from sentence_transformers import SentenceTransformer

from config import (
    CHUNKS_PATH,
    EMBED_MODEL,
    INDEX_PATH,
    NOT_FOUND_THRESHOLD,
    QUERY_PREFIX,
    TEST_SET_PATH,
    TOP_K,
)

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


class Retriever:
    def __init__(self) -> None:
        with open(CHUNKS_PATH, encoding="utf-8") as f:
            self.chunks = json.load(f)
        self.index = faiss.read_index(str(INDEX_PATH))
        self.model = SentenceTransformer(EMBED_MODEL)
        if self.index.ntotal != len(self.chunks):
            raise ValueError("Index and chunks file do not match: rebuild the index.")

    def search(self, question: str) -> dict:
        qv = self.model.encode([QUERY_PREFIX + question], normalize_embeddings=True).astype("float32")
        scores, idx = self.index.search(qv, TOP_K)
        hits = [
            {"score": float(s), "chunk": self.chunks[int(i)]}
            for s, i in zip(scores[0], idx[0])
        ]
        top1 = hits[0]["score"]
        return {
            "question": question,
            "top1_score": top1,
            "answerable": top1 >= NOT_FOUND_THRESHOLD,  # the whole refusal rule
            "hits": hits,
        }


def main() -> None:
    with open(TEST_SET_PATH, encoding="utf-8") as f:
        tests = json.load(f)
    r = Retriever()

    correct = 0
    wrong = []
    for t in tests:
        res = r.search(t["question"])
        should_answer = t["type"] == "answerable"
        ok = res["answerable"] == should_answer
        correct += ok
        if not ok:
            wrong.append((t["id"], t["type"], round(res["top1_score"], 3), t["question"][:60]))

    n_ans = sum(1 for t in tests if t["type"] == "answerable")
    n_oos = len(tests) - n_ans
    print(f"Threshold: {NOT_FOUND_THRESHOLD}   top-k: {TOP_K}")
    print(f"Refusal accuracy: {correct}/{len(tests)}  (answerable: {n_ans}, out-of-scope: {n_oos})")
    print(f"Wrong decisions: {wrong}")

    # Does at least one expected chunk appear in the top-k for answerable questions?
    hit_k = 0
    for t in tests:
        if t["type"] != "answerable":
            continue
        res = r.search(t["question"])
        ids = {h["chunk"]["chunk_id"] for h in res["hits"]}
        hit_k += bool(ids & set(t["expected_chunks"]))
    print(f"hit@{TOP_K} through this module: {hit_k}/{n_ans}")

    print("\nOne example of what search() returns for an out-of-scope question:")
    res = r.search("What is the price of paneer in Mumbai?")
    print(f"  top1 score {res['top1_score']:.3f}, answerable: {res['answerable']}")


if __name__ == "__main__":
    main()