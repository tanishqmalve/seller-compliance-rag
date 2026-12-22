"""
Streamlit app for the GST Compliance RAG (seller focus).
Run from the project root: streamlit run streamlit_app.py
Retrieval, refusal and citation logic stay in src/. This file only displays it.
"""
import os
import re
import sys
from pathlib import Path

import streamlit as st

# On Streamlit Cloud the key comes from the app's Secrets; locally it comes from .env.
# This must run BEFORE the src imports below.
try:
    for _name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        if _name in st.secrets and not os.environ.get(_name):
            os.environ[_name] = st.secrets[_name]
except Exception:
    pass  # no secrets file locally: .env is used instead

sys.path.insert(0, str(Path(__file__).parent / "src"))

from answer import answer  # noqa: E402
from config import NOT_FOUND_THRESHOLD  # noqa: E402
from retrieve import Retriever  # noqa: E402

st.set_page_config(page_title="GST Compliance RAG (seller focus)", page_icon="📄")

EXAMPLES = [
    "What is the rate of TCS notified by the Government?",
    "How can I change the legal name of my business in my GST registration?",
    "What is the price of paneer in Mumbai?",
]

SOURCES_COVERED = """### Sources covered
| Document | Document date | Note |
|---|---|---|
| 57th GST Council FAQ | 2026-10-08 | Council recommendations, not settled law |
| GST Council Law Committee, FAQs on TCS | 2018-11-30 | Old document, partly outdated (including the TCS rate) |

Questions outside these two documents should get "Not found"."""


@st.cache_resource(show_spinner="Loading the search index (first start takes a minute)...")
def get_retriever() -> Retriever:
    return Retriever()


def renumber(text: str, sources: list) -> tuple:
    """Show cited sources as S1..Sn instead of their retrieval rank."""
    mapping = {s["marker"]: f"[S{n}]" for n, s in enumerate(sources, start=1)}
    new_text = re.sub(r"\[S\d+\]", lambda m: mapping.get(m.group(0), m.group(0)), text)
    new_sources = [{**s, "marker": mapping[s["marker"]]} for s in sources]
    return new_text, new_sources


def show_result(r: dict) -> None:
    text, sources = r["answer"], r["sources"]
    if r["citation_ok"]:
        text, sources = renumber(text, sources)
    if r["citation_ok"] is False:
        st.warning("The citation check failed. Do not rely on this answer.")
    st.markdown(text)
    if sources:
        st.markdown("#### Sources")
        for s in sources:
            st.markdown(f"- **{s['marker']}** {s['title']}, dated {s['date']}, {s['pages']}")
    if r["caveats"]:
        st.markdown("#### Check before you act")
        for c in r["caveats"]:
            st.markdown(f"- {c}")
    st.caption(
        f"Top-1 dense score: {r['top1_score']:.3f} "
        f"(threshold for answering: {NOT_FOUND_THRESHOLD})"
    )


def set_question(text: str) -> None:
    st.session_state["q"] = text
    st.session_state["run"] = True


def request_run() -> None:
    st.session_state["run"] = True


st.title("GST Compliance RAG (seller focus)")
st.write("Answers come only from two official GST documents, with page citations.")

st.session_state.setdefault("q", "")
st.session_state.setdefault("run", False)

st.text_input("Your question", key="q", on_change=request_run)
st.button("Ask", type="primary", on_click=request_run)

st.caption("Examples:")
for i, ex in enumerate(EXAMPLES):
    st.button(ex, key=f"ex{i}", on_click=set_question, args=(ex,))

if st.session_state["run"]:
    st.session_state["run"] = False
    question = st.session_state["q"].strip()
    if not question:
        st.info("Type a question first.")
    else:
        try:
            with st.spinner("Searching the documents..."):
                result = answer(question, get_retriever())
            show_result(result)
        except Exception as exc:  # Gemini unavailable, quota, missing key
            print(f"[error] {type(exc).__name__}: {exc}")
            st.error("The answer service is unavailable right now. Please try again in a minute.")

st.divider()
st.markdown(SOURCES_COVERED)
