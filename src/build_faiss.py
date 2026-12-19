from pathlib import Path

import faiss
import numpy as np

EMB_PATH = Path("data/processed/embeddings.npy")
INDEX_PATH = Path("data/processed/faiss.index")


def main():
    emb = np.load(EMB_PATH).astype("float32")
    n, dim = emb.shape
    print("Embeddings:", emb.shape)

    index = faiss.IndexFlatIP(dim)
    index.add(emb)
    print("Vectors in index:", index.ntotal)

    faiss.write_index(index, str(INDEX_PATH))
    print("Saved to", INDEX_PATH)

    # Self-test: use row 0's own vector as the query (must stay 2D)
    query = emb[0:1]
    scores, ids = index.search(query, 3)
    print("Top 3 row numbers:", ids[0])
    print("Top 3 scores:", scores[0])


if __name__ == "__main__":
    main()