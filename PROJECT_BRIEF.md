# Seller Compliance RAG: project brief

## Why I'm building this
Small online sellers in India have to deal with GST and other compliance rules, spread across many government PDFs. A normal chatbot will often give an answer that sounds right but isn't, and for compliance questions a wrong answer can cost a seller real money. So I wanted an assistant that only answers from official documents, shows where each answer came from, and says "Not found" instead of guessing.

## What it does
- Answers questions using only two official, date-stamped documents
- Shows which document, its date and which page each answer came from
- Says "Not found" when the documents don't cover the question, instead of guessing
- Adds a caveat to every answer: the 57th FAQ holds Council recommendations, and the 2018 TCS FAQ is an old document, so current rules must be checked

## Scope (v1)
Corpus = 2 documents only:
1. The 57th GST Council FAQ (document date 2026-10-08, 47 pages). It holds Council recommendations, not settled law, and Q16 is missing in the source.
2. The GST Council Law Committee "FAQs on TCS" (document date 2018-11-30, 11 pages, e-commerce operators and sellers). It is outdated on the TCS rate (Notification 15/2024-Central Tax, effective 10 July 2024, reduced it to 0.5% in total) and other answers may be outdated too.

Nothing else is in the corpus, and no unofficial summaries are used.

## One thing I learned early
I asked Gemini about the GST Council's 57th meeting (8 Oct 2026) with no documents given. It didn't make up decisions, but it confidently said the meeting hadn't happened yet, which is wrong. So the model can't be trusted to know what it doesn't know. The "Not found" decision has to be made outside the model, from what the retrieval step actually finds in the documents.

## How it works
1. Read the PDFs page by page and keep the page numbers
2. Split the text into chunks, one chunk per question in these Q&A documents
3. Embed the chunks with bge-small and search them with FAISS (BM25 and a hybrid were built and compared, and dense search was best or tied)
4. If the top dense score is below the threshold (0.735), answer "Not found" without calling the model
5. Otherwise send the top matching chunks to Gemini with the rule: answer only from these chunks and cite them
6. Check the citations, and build the source lines and caveats in code from chunk metadata, not from the model

## Results
- Test set: 30 questions written by me (22 answerable, 8 out of scope)
- Retrieval hit@1/3/5 on the 22 answerable questions: dense 19/21/22, BM25 17/21/21, hybrid 19/21/21
- Refusal accuracy: 30/30 at the threshold of 0.735
- Honest limit: the gap between answerable and out-of-scope scores is narrow (0.037) and many test questions copy the document wording, so real questions will score lower

## What I learned building it
- A vector index always returns the nearest chunks and never says "no match", so "Not found" has to be a rule on scores, decided before the model is called.
- The threshold belongs on the dense score only. BM25 scores can't be compared across questions.
- Fixed-size chunks break citations. Splitting by question keeps one answer per chunk.
- A model invents page numbers and dates, so the code builds them from chunk metadata.
- A citation check proves that a cited source exists, not that it supports the sentence. That is a known gap.

## Stack
Python (no LangChain or LlamaIndex in the core), pypdf, bge-small (BAAI/bge-small-en-v1.5), FAISS, rank-bm25, Gemini free tier, Streamlit, Streamlit Community Cloud, GitHub

## Status
Version 1 is built, tested and deployed. Live demo: https://seller-compliance-rag-4k6wfzgbxsmrjlvkwrrwvg.streamlit.app/
Known gaps are listed in the README.
