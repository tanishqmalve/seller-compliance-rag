"""
Answer step: retrieve -> Not found rule -> Gemini -> citation check -> sources and caveats.

The model writes only the answer text with [S1], [S2] markers.
Sources (title, date, pages) and caveats are built by THIS code from chunk metadata.
Run directly (python src/answer.py) to try four questions.
"""
import os
import re
import sys
import time

from google import genai
from google.genai import types

from config import (
    GEMINI_FALLBACK_MODEL,
    GEMINI_MODEL,
    GEMINI_RETRIES,
    GEMINI_RETRY_WAIT_SECONDS,
)
from retrieve import Retriever

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

NOT_FOUND_TEXT = (
    "Not found. I could not find this in the documents I cover "
    "(the 57th GST Council FAQ and the 2018 GST Council FAQs on TCS)."
)

CAVEATS = {
    "gst57": "This comes from the 57th GST Council FAQ (document date 2026-10-08). It records Council "
             "RECOMMENDATIONS, not settled law.",
    "gst-tcs-faq-2018": "This comes from the GST Council Law Committee FAQs on TCS (document date 2018-11-30). "
                        "It is an old document and some answers, such as the TCS rate, have since changed. "
                        "Please check current rules.",
}

SYSTEM_PROMPT = """You answer questions about GST compliance for sellers, using ONLY the numbered sources provided.
Rules:
1. Use only facts stated in the sources. Do not add outside knowledge.
2. After every sentence that uses a source, add its marker like [S1] or [S2][S3].
3. If a source is dated 2018, say that the 2018 FAQ states it (do not present it as current).
4. If the sources do not contain the answer, reply with exactly: NOT FOUND
5. Be concise: 2 to 6 sentences, plain language, no headings."""


def page_label(chunk: dict) -> str:
    s, e = chunk["start_page"], chunk["end_page"]
    pdf = f"PDF p. {s}" if s == e else f"PDF pp. {s}-{e}"
    ps, pe = chunk.get("printed_start_page"), chunk.get("printed_end_page")
    if ps is not None and pe is not None:
        printed = f"printed Page {ps}" if ps == pe else f"printed Pages {ps}-{pe}"
        return f"{pdf} ({printed} of 11)"
    return pdf


def build_prompt(question: str, hits: list) -> str:
    blocks = []
    for n, h in enumerate(hits, start=1):
        c = h["chunk"]
        blocks.append(
            f"[S{n}] Document: {c['doc_title']} | document date: {c['doc_date']} | {page_label(c)}\n{c['text']}"
        )
    return SYSTEM_PROMPT + "\n\nSOURCES:\n" + "\n\n".join(blocks) + f"\n\nQUESTION: {question}\nANSWER:"


def call_gemini(prompt: str) -> tuple:
    """Try the main model with retries, then the fallback model. Returns (text, model_used)."""
    client = genai.Client()  # reads GEMINI_API_KEY from the environment
    cfg = types.GenerateContentConfig(temperature=0.0)
    last_error = None
    for model in (GEMINI_MODEL, GEMINI_FALLBACK_MODEL):
        for attempt in range(1, GEMINI_RETRIES + 1):
            try:
                resp = client.models.generate_content(model=model, contents=prompt, config=cfg)
                text = (resp.text or "").strip()
                if text:
                    return text, model
                last_error = "empty response"
            except Exception as exc:  # network, quota, bad model name
                last_error = f"{type(exc).__name__}: {str(exc)[:150]}"
            time.sleep(GEMINI_RETRY_WAIT_SECONDS * attempt)
        print(f"   [warn] {model} failed after {GEMINI_RETRIES} tries: {last_error}")
    raise RuntimeError(f"All Gemini models failed. Last error: {last_error}")


def answer(question: str, retriever: Retriever) -> dict:
    res = retriever.search(question)
    out = {"question": question, "top1_score": res["top1_score"], "model": None,
           "answer": NOT_FOUND_TEXT, "sources": [], "caveats": [], "citation_ok": None, "note": ""}

    if not res["answerable"]:  # decided BEFORE Gemini, on the dense score only
        out["note"] = "refused by score rule (no Gemini call)"
        return out

    text, model = call_gemini(build_prompt(question, res["hits"]))
    out["model"] = model

    if text.strip().upper().startswith("NOT FOUND"):
        out["note"] = "score passed but the model said NOT FOUND (backup refusal)"
        return out

    cited = sorted({int(n) for n in re.findall(r"\[S(\d+)\]", text)})
    valid = [n for n in cited if 1 <= n <= len(res["hits"])]
    out["citation_ok"] = bool(valid) and len(valid) == len(cited)
    out["answer"] = text
    for n in valid:
        c = res["hits"][n - 1]["chunk"]
        out["sources"].append({"marker": f"[S{n}]", "title": c["doc_title"], "date": c["doc_date"],
                               "pages": page_label(c), "chunk_id": c["chunk_id"]})
    for doc_id in dict.fromkeys(s for n in valid for s in [res["hits"][n - 1]["chunk"]["doc_id"]]):
        out["caveats"].append(CAVEATS[doc_id])
    if not out["citation_ok"]:
        out["note"] = f"CITATION CHECK FAILED (cited {cited}, valid {valid})"
    return out


def show(r: dict) -> None:
    print("=" * 78)
    print(f"Q: {r['question']}")
    print(f"top1 dense score: {r['top1_score']:.3f} | model: {r['model']} | citation_ok: {r['citation_ok']} | {r['note']}")
    print(f"\n{r['answer']}\n")
    for s in r["sources"]:
        print(f"  {s['marker']} {s['title']} | dated {s['date']} | {s['pages']} | {s['chunk_id']}")
    for c in r["caveats"]:
        print(f"  Caveat: {c}")


def main() -> None:
    if not os.environ.get("GEMINI_API_KEY"):
        print('GEMINI_API_KEY is not set in this window. Run: $env:GEMINI_API_KEY = "your-key-here"')
        return
    retriever = Retriever()
    for q in [
        "What is the rate of TCS notified by the Government?",
        "How can I change the legal name of my business in my GST registration?",
        "What is the revised timeline for issuing the provisional refund order?",
        "What is the price of paneer in Mumbai?",
    ]:
        show(answer(q, retriever))


if __name__ == "__main__":
    main()