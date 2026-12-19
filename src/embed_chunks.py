import json
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

CHUNKS_PATH = Path("data/processed/chunks.json")
EMB_PATH = Path("data/processed/embeddings.npy")
MODEL_NAME = "BAAI/bge-small-en-v1.5"


def main():
    chunks = json.loads(CHUNKS_PATH.read_text(encoding="utf-8"))
    texts = [c["text"] for c in chunks]
    print(f"Loaded {len(texts)} chunks")

    model = SentenceTransformer(MODEL_NAME)
    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        batch_size=16,
        show_progress_bar=True,
    )
    embeddings = np.asarray(embeddings, dtype="float32")

    print("Shape:", embeddings.shape)
    print("Norm of vector 0:", float(np.linalg.norm(embeddings[0])))

    np.save(EMB_PATH, embeddings)
    print("Saved to", EMB_PATH)


if __name__ == "__main__":
    main()