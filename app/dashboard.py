"""gemini-search-agent dashboard."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gemini_search_agent.runner import ask  # noqa: E402


st.set_page_config(page_title="gemini-search-agent", layout="wide", page_icon=":mag:")
st.title("gemini-search-agent")
st.caption(
    "Natural-language Elasticsearch search agent on Google Cloud Agent Builder "
    "(ADK) + Gemini 2.5, wired to the Elastic MCP server. Apache 2.0."
)

with st.sidebar:
    st.header("Ask Elasticsearch")
    question = st.text_area(
        "Your question",
        value="How many ERROR-level logs are there, and which service is the worst offender?",
        height=120,
    )
    model = st.selectbox(
        "Gemini model",
        options=["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.5-flash-lite"],
        index=0,
    )
    stub = st.toggle(
        "Use stub Elastic MCP",
        value=True,
        help="On = local stub with canned indices. Off = real cluster (set ES_URL + ES_API_KEY).",
    )
    run = st.button("Run search", type="primary", use_container_width=True)
    st.divider()
    st.caption(
        f"Project: `{os.getenv('GOOGLE_CLOUD_PROJECT', 'not-set')}`  "
        f"Vertex AI: `{os.getenv('GOOGLE_GENAI_USE_VERTEXAI', 'true')}`"
    )

st.markdown(
    """
The agent walks these Elastic MCP tools to answer search questions:
- **list_indices** to see what's on the cluster
- **get_mappings** to read field types before querying
- **search** for full-text + bool/range/term queries
- **count_errors** for log-level summaries
"""
)

if run:
    with st.status("Running Vertex AI Gemini...", expanded=True) as status:
        t0 = time.perf_counter()
        try:
            resp = ask(question, stub=stub, model=model)
        except Exception as e:  # pragma: no cover
            status.update(label=f"Error: {e}", state="error")
            st.exception(e)
            st.stop()
        elapsed = (time.perf_counter() - t0) * 1000
        status.update(label=f"Done in {elapsed:.0f} ms", state="complete")

    st.subheader("Answer")
    st.markdown(resp.final_text or "_(no final response)_")

    with st.expander(f"Agent event trace ({len(resp.events)} events)"):
        for i, ev in enumerate(resp.events):
            st.markdown(f"**{i}.** author=`{ev.get('author')}` final=`{ev.get('is_final')}`")
            text = ev.get("text") or ""
            if text:
                st.code(text[:1500], language=None)
else:
    st.info("Use the sidebar to fire a query against the stub Elasticsearch cluster.")
