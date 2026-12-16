# Seller Compliance RAG: Project Brief

## Why I'm building this
Small online sellers in India have to deal with GST, Udyam registration, shop and establishment rules, and marketplace onboarding. The rules are spread across many government PDFs, and a normal chatbot will often give an answer that sounds right but isn't. For compliance questions a wrong answer can cost a seller real money, so I wanted an assistant that only answers from official documents.

## What it does
- Answers questions using only official, date-stamped documents
- Shows which document and which page each answer came from
- Says "Not found" when the documents don't cover the question, instead of guessing

## One thing I learned early
I asked Gemini about the GST Council's 57th meeting (8 Oct 2026) with no documents given. It didn't make up decisions, but it confidently said the meeting hadn't happened yet, which is wrong. So the model can't be trusted to know what it doesn't know. The "Not found" decision has to be made outside the model, from what the retrieval step actually finds in the documents.

## How it will work
1. Read the PDFs page by page and keep the page numbers
2. Split the text into chunks (by question where the document is a Q&A)
3. Search with both keyword search (BM25) and meaning-based search (bge-small embeddings with FAISS)
4. If the best matches aren't good enough, answer "Not found"
5. Otherwise send the matching chunks to Gemini with the rule: answer only from these chunks and cite them

## Stack
Python (no LangChain or LlamaIndex in the core), pypdf, bge-small, FAISS, rank-bm25, Gemini free tier, Gradio, Hugging Face Spaces, GitHub

## Documents
Official sources only. Files are named source_topic_YYYY-MM-DD.pdf, where the date is the document's own date. The download date is stored separately in the metadata. The first document is the GST Council 57th meeting FAQ (47 pages). Some of what it explains is only a Council recommendation, not final law, so answers should quote its wording and date.

## Status
Setup, GitHub repo and first PDF are done. Gemini and bge-small both tested. Working on the PDF loader next. Target: deployed by 20 Dec 2026.