import search_bm25
import search_dense


def fuse(question, k=5, pool=20, c=60):
    dense = search_dense.search(question, k=pool)
    sparse = search_bm25.search(question, k=pool)

    table = {}

    def entry(row, chunk):
        if row not in table:
            table[row] = {
                "row": row,
                "chunk": chunk,
                "rrf": 0.0,
                "dense_rank": None,
                "dense_score": None,
                "bm25_rank": None,
            }
        return table[row]

    for rank, (score, row, chunk) in enumerate(dense, start=1):
        e = entry(row, chunk)
        e["rrf"] += 1.0 / (c + rank)
        e["dense_rank"] = rank
        e["dense_score"] = score

    for rank, (score, row, chunk) in enumerate(sparse, start=1):
        e = entry(row, chunk)
        e["rrf"] += 1.0 / (c + rank)
        e["bm25_rank"] = rank

    ranked = sorted(table.values(), key=lambda e: e["rrf"], reverse=True)
    return ranked[:k]


def show(question):
    print("\nQUESTION:", question)
    for e in fuse(question):
        c = e["chunk"]
        print(
            f"  rrf {e['rrf']:.4f}  dense_rank {e['dense_rank']}  "
            f"bm25_rank {e['bm25_rank']}  {c['chunk_id']}  "
            f"pages {c['start_page']}-{c['end_page']}"
        )


if __name__ == "__main__":
    show("What changes were introduced for amendment of GST registration?")
    show("How do I make paneer butter masala?")