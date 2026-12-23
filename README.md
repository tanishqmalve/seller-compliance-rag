# Seller Compliance RAG (GST Compliance RAG, seller focus)

A retrieval-augmented assistant that answers GST questions **only from two official, date-stamped documents**, shows the document, its date and the page for every answer, and says **"Not found"** when the documents do not cover the question.

**Live demo:** https://seller-compliance-rag-4k6wfzgbxsmrjlvkwrrwvg.streamlit.app/

> This is a grounded-retrieval demo over two dated documents. It is **not a compliance advisor** and not legal or tax advice. One of the two documents is from 2018 and is partly outdated (see "Known source issues"). Always check current rules before acting.

## What it does

- Answers only from the documents below, with `[S1]`-style citations tied to document title, document date and PDF page (plus the printed page label where the PDF has one).
- Refuses with "Not found" when the best match is not close enough. This decision is made by a score rule **before** any model call.
- Adds a caveat under every answer: the 57th FAQ holds Council recommendations, and the 2018 TCS FAQ is an old document.

## Scope (v1)

| Document | Document date | Pages | Notes |
|---|---|---|---|
| 57th GST Council FAQ | 2026-10-08 | 47 | Holds Council **recommendations**, not settled law. Q16 is missing in the source. |
| GST Council Law Committee, "FAQs on TCS" (e-commerce operators and sellers) | 2018-11-30 | 11 (12 PDF pages, page 1 is a cover) | Outdated on the TCS rate and possibly elsewhere. |

The index holds 176 chunks: 145 from the 57th FAQ and 31 from the TCS FAQ. Nothing else is in the corpus. No unofficial summaries are used.

## How it works

1. **Load and chunk.** The PDFs are read page by page with pypdf, keeping page numbers. The Q&A documents are split by question, so one chunk is one question and its answer.
2. **Embed and index.** `BAAI/bge-small-en-v1.5` (384 dimensions) embeddings in a FAISS `IndexFlatIP` index. BM25 (rank-bm25) is built for the comparison below.
3. **Decide before the model.** FAISS always returns the nearest chunks and never says "no match". So the "Not found" rule is a threshold on the **top-1 dense (cosine) score**: below 0.735, the app refuses without calling Gemini. The threshold is never on BM25 scores (not comparable across questions) and never on the model saying "I don't know".
4. **Answer.** Otherwise the top 5 chunks go to Gemini as numbered sources, temperature 0, with the instruction to use only those sources and cite them.
5. **Check and build the footer in code.** The code checks that the answer has at least one `[S#]` marker and that every marker points to a real source. The source lines (title, date, pages) and the caveats are built **by the code from chunk metadata**, not by the model, because a model invents page numbers and dates.

## Evaluation

The test set (`eval/test_set.json`) has 30 questions written by me: 22 answerable (12 from the 57th FAQ, 10 from the TCS FAQ) and 8 out-of-scope (for example paneer prices, cricket, FSSAI, income tax slabs).

**Retrieval, hit@k** (does an expected chunk appear in the top k, of 22 answerable questions):

| Method | hit@1 | hit@3 | hit@5 |
|---|---|---|---|
| Dense (bge-small + FAISS) | 19 | 21 | 22 |
| BM25 | 17 | 21 | 21 |
| Hybrid (dense + BM25) | 19 | 21 | 21 |

Dense was best or tied at every k, so the app uses dense retrieval.

**Refusal accuracy: 30/30** at threshold 0.735. Top-1 dense scores run 0.754 to 0.926 for answerable questions and 0.493 to 0.717 for out-of-scope ones. The threshold is the midpoint of the gap (0.717 and 0.754).

Reproduce with `python src/eval_retrieval.py` and `python src/retrieve.py`.

## Known source issues

- The 57th FAQ records Council **recommendations**, not settled law, and Q16 is missing in the source.
- The 2018 TCS FAQ is outdated on the TCS rate: Notification 15/2024-Central Tax (effective 10 July 2024) reduced it to 0.5% in total. The app can still quote the 2018 rates, for example 1% under IGST, with the document date and a "check current rules" caveat. Other 2018 answers may also be outdated.

## Known gaps

- The threshold gap is narrow (0.037) and rests on only 8 out-of-scope questions. Many of my test questions copy the chunk wording, so real, paraphrased questions will score lower and some correct questions may be refused.
- The citation check proves that a cited source exists, not that it supports the sentence.
- The Gemini fallback path was changed after the old fallback model was retired and has not been tested end to end. The main model sometimes returns 503 when busy.
- Three TCS chunks that run across a page break (Q19, Q22, Q28) have their question text out of order. In the 57th PDF, heading lines trail the previous chunk in the Q/Ans zone. Page 6, section 3, Q1 sub-parts were never examined.
- Page-lookup code is duplicated across the chunk builders.
- The answer prompt should say "recommends" for the 57th FAQ.
- Incremental ingestion is not built: adding a document means rebuilding the index.
- Latency logging is not built. Cost logging was deliberately skipped.

## Run it locally

Python 3.11. Windows PowerShell shown.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in the project root (it is git-ignored) with your own Gemini API key:

```
GEMINI_API_KEY=your-key-here
```

Then:

```powershell
streamlit run streamlit_app.py
```

The committed `data/processed/chunks_all.json` and `data/index/faiss_all.index` are all the app needs, so the PDFs are not required to run it.

## Deployment

Hosted on Streamlit Community Cloud from this repository (`streamlit_app.py`). The Gemini key is stored in the app's Secrets, never in the repository.

## Configuration

Paths, the embedding model, `TOP_K`, `NOT_FOUND_THRESHOLD`, and the Gemini model names (main and fallback) all live in `src/config.py`.

## Repository layout

```
streamlit_app.py            the web app (display only)
requirements.txt
src/config.py               paths, models, threshold, retry settings
src/retrieve.py             Retriever: dense search and the Not-found rule
src/answer.py               Gemini answer step, citation check, sources and caveats
src/build_chunks_tcs_v2.py  chunker for the 2018 TCS FAQ
src/build_index_all.py      builds the combined chunks, embeddings and FAISS index
src/eval_retrieval.py       dense vs BM25 vs hybrid hit@k
src/check_test_set.py       validates the test set file
eval/test_set.json          30 test questions
data/processed/             chunks_all.json
data/index/                 faiss_all.index
```
