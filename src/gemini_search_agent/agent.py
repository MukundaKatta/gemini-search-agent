"""ADK Gemini agent wired to the Elastic MCP server (stub by default,
real cluster via env vars). Takes plain-English search/log questions and
walks the Elastic tools to answer them."""

from __future__ import annotations

import os
import sys
from typing import Any


try:
    from google.adk.agents import LlmAgent
    from google.adk.tools.mcp_tool import McpToolset
    from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
    from mcp import StdioServerParameters
    _ADK_AVAILABLE = True
except ImportError:  # pragma: no cover
    _ADK_AVAILABLE = False


SYSTEM_PROMPT = """\
You are an Elasticsearch search analyst. The user asks questions in plain
English about logs or product data, and you walk the Elastic MCP tools to
answer them.

Always start by calling `list_indices` to see what's available, then
`get_mappings` for the relevant index so you query against fields that
actually exist.

Pick the right tool:
- "how many errors" or "error count" -> call `count_errors`.
- Specific log lookups (slow queries, specific user, specific status code)
  -> call `search` with a bool / must / range / term combo.
- Product searches by name, price, or stock -> call `search` on the
  products index.

Format your final answer with EXACTLY these labeled sections:

ANSWER: <one-sentence direct answer>
QUERY: <the exact tool(s) and arguments you actually called>
EVIDENCE: <2-4 bullets, each citing numbers or docs copied from the tool output>
NEXT STEP: <one concrete follow-up the analyst could try>

Numbers in your answer must come from the tool output. Do not estimate.
"""


def _elastic_toolset(stub: bool = True) -> Any:
    if not _ADK_AVAILABLE:
        raise ImportError("Install google-adk and mcp: pip install google-adk mcp")
    if stub:
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "gemini_search_agent.mcp_stub"],
            env={**os.environ, "PYTHONUNBUFFERED": "1"},
        )
    else:
        # Real Elastic MCP server via Docker
        params = StdioServerParameters(
            command="docker",
            args=["run", "-i", "--rm",
                  "-e", f"ES_URL={os.environ['ES_URL']}",
                  "-e", f"ES_API_KEY={os.environ['ES_API_KEY']}",
                  "docker.elastic.co/mcp/elasticsearch"],
            env={**os.environ},
        )
    return McpToolset(connection_params=StdioConnectionParams(server_params=params))


def build_agent(model: str = "gemini-2.5-flash", stub: bool = True) -> Any:
    if not _ADK_AVAILABLE:
        return None
    return LlmAgent(
        model=model,
        name="gemini_search_agent",
        instruction=SYSTEM_PROMPT,
        tools=[_elastic_toolset(stub=stub)],
    )
