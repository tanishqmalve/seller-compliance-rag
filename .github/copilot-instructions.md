# Project: Seller Compliance RAG

A RAG assistant for small online sellers in India (GST, Udyam,
shop-and-establishment rules, marketplace onboarding).

## Hard rules
- Answer ONLY from the retrieved official documents. Never use
  outside knowledge for the answer text.
- Every answer must cite the source file, page number and the
  document's date.
- If the retrieved text does not support an answer, return exactly:
  "Not found in the provided documents."

## Code style
- Plain Python only. Do NOT use LangChain or LlamaIndex in the core
  pipeline (src/). 
- Libraries: pypdf, sentence-transformers (bge-small), faiss-cpu,
  rank-bm25, numpy, python-dotenv, google-generativeai, gradio.
- Small functions, one clear job each, type hints, short comments
  explaining WHY. The owner must be able to explain every line.
- Read secrets with python-dotenv from .env. Never hardcode API keys.
- Windows paths: use pathlib.Path, not string paths.

## Layout
- src/ code, data/raw_pdfs source PDFs, data/processed text and chunks,
  data/index FAISS index (not in Git), eval/ test set and results.