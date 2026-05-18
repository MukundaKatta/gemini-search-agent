"""Stub Elasticsearch MCP server.

Exposes the same tool names as the official `@elastic/mcp-server-elasticsearch`
npm package (`list_indices`, `get_mappings`, `search`) plus a couple of small
convenience tools the agent uses to answer log-investigation questions
without going through a full ES cluster. Canned realistic data: 2 indices,
a few hundred log + product documents.

Run with: python -m gemini_search_agent.mcp_stub
"""

from __future__ import annotations

import asyncio
import json
import random
import re
from datetime import datetime, timedelta, timezone
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent


NOW = datetime.now(timezone.utc)
_RNG = random.Random(2026)


_INDICES = {
    "service-logs-2026.05": {
        "doc_count": 482,
        "mappings": {
            "@timestamp":     "date",
            "service.name":   "keyword",
            "log.level":      "keyword",
            "message":        "text",
            "http.status":    "integer",
            "http.duration_ms": "float",
            "user.id":        "keyword",
        },
    },
    "products": {
        "doc_count": 35,
        "mappings": {
            "name":      "text",
            "sku":       "keyword",
            "price":     "float",
            "in_stock":  "boolean",
            "category":  "keyword",
            "tags":      "keyword",
            "rating":    "float",
        },
    },
}


def _build_logs(n: int = 482) -> list[dict[str, Any]]:
    services = ["checkout-api", "payment-svc", "search-svc", "recommendation-svc"]
    levels   = ["INFO", "INFO", "INFO", "INFO", "WARN", "ERROR"]
    messages = {
        "INFO":  ["Request handled successfully.",
                  "Cache hit.",
                  "DB query returned in {ms} ms."],
        "WARN":  ["Slow query detected ({ms} ms).",
                  "Cache miss, falling back to DB.",
                  "Retry triggered for upstream timeout."],
        "ERROR": ["HikariPool-1 Connection is not available, request timed out after 30000ms.",
                  "Upstream returned 503; circuit breaker opened.",
                  "Unhandled exception: NullPointerException in OrderService.confirm()."],
    }
    out = []
    for i in range(n):
        lvl = _RNG.choice(levels)
        ms  = _RNG.randint(80, 4000 if lvl == "ERROR" else 600)
        msg = _RNG.choice(messages[lvl]).format(ms=ms)
        out.append({
            "@timestamp":      (NOW - timedelta(minutes=_RNG.randint(0, 240))).isoformat(),
            "service.name":    _RNG.choice(services),
            "log.level":       lvl,
            "message":         msg,
            "http.status":     _RNG.choice([200, 200, 200, 201, 204, 400, 404, 500, 503]),
            "http.duration_ms": ms,
            "user.id":         f"u_{_RNG.randint(0, 999):04d}",
        })
    return out


def _build_products() -> list[dict[str, Any]]:
    names = [
        ("Aurora Mech Keyboard",   "kb-aurora",   "keyboards",  149.0, 4.6, True,  ["mechanical", "rgb"]),
        ("Eclipse Mouse",          "ms-eclipse",  "mice",         59.0, 4.3, True,  ["wireless"]),
        ("Halo Monitor 27",        "mn-halo-27", "monitors",    329.0, 4.7, False, ["4k", "hdr"]),
        ("Lattice Standing Desk",  "dsk-lattice", "furniture",   459.0, 4.5, True,  ["standing", "adjustable"]),
        ("Verge Webcam Pro",       "cam-verge",   "webcams",     119.0, 4.2, True,  ["1080p", "usb-c"]),
    ]
    out = []
    for n, sku, cat, price, rating, stock, tags in names:
        out.append({
            "name":     n, "sku": sku, "price": price,
            "rating":   rating, "in_stock": stock,
            "category": cat, "tags": tags,
        })
    return out


_LOGS = _build_logs()
_PRODUCTS = _build_products()


def list_indices_response() -> dict[str, Any]:
    return {"indices": [
        {"name": k, "doc_count": v["doc_count"]} for k, v in _INDICES.items()
    ]}


def get_mappings_response(index: str) -> dict[str, Any]:
    spec = _INDICES.get(index)
    if not spec:
        return {"error": f"unknown index {index!r}"}
    return {"index": index, "mappings": spec["mappings"], "doc_count": spec["doc_count"]}


def _match_docs(docs: list[dict[str, Any]], query: dict[str, Any]) -> list[dict[str, Any]]:
    """Tiny subset of ES query DSL: term + range + match + must combo."""
    results = list(docs)
    if not query:
        return results

    def matches(doc: dict[str, Any], clause: dict[str, Any]) -> bool:
        if "term" in clause:
            field, value = next(iter(clause["term"].items()))
            return doc.get(field) == value
        if "match" in clause:
            field, value = next(iter(clause["match"].items()))
            return value.lower() in str(doc.get(field, "")).lower()
        if "range" in clause:
            field, ops = next(iter(clause["range"].items()))
            v = doc.get(field)
            if v is None:
                return False
            for op, op_val in ops.items():
                if op == "gte" and not (v >= op_val): return False
                if op == "lte" and not (v <= op_val): return False
                if op == "gt"  and not (v >  op_val): return False
                if op == "lt"  and not (v <  op_val): return False
            return True
        if "bool" in clause:
            must = clause["bool"].get("must") or []
            return all(matches(doc, c) for c in must)
        return True

    return [d for d in results if matches(d, query)]


def search_response(index: str, query: dict[str, Any] | None, size: int = 10) -> dict[str, Any]:
    docs = _LOGS if index.startswith("service-logs") else _PRODUCTS if index == "products" else []
    matched = _match_docs(docs, query or {"match_all": {}})
    return {
        "index":  index,
        "query":  query or {"match_all": {}},
        "total":  len(matched),
        "hits":   [{"_index": index, "_source": d} for d in matched[:size]],
    }


def count_errors_response(service: str | None = None) -> dict[str, Any]:
    """Convenience tool the agent can use to count ERROR logs (optionally by service)."""
    docs = [d for d in _LOGS if d["log.level"] == "ERROR"]
    if service:
        docs = [d for d in docs if d["service.name"] == service]
    by_service: dict[str, int] = {}
    for d in docs:
        by_service[d["service.name"]] = by_service.get(d["service.name"], 0) + 1
    return {
        "service_filter": service,
        "total_errors":   len(docs),
        "by_service":     by_service,
    }


def _make_server() -> Server:
    server = Server("elastic-stub")

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        return [
            Tool(name="list_indices",
                 description="List all indices on this Elasticsearch cluster with their document counts.",
                 inputSchema={"type": "object", "properties": {}, "required": []}),
            Tool(name="get_mappings",
                 description="Get field types (mapping) for a specific Elasticsearch index.",
                 inputSchema={"type": "object",
                              "properties": {"index": {"type": "string"}},
                              "required": ["index"]}),
            Tool(name="search",
                 description=("Run an Elasticsearch query against an index. Supports a subset of "
                              "the ES DSL: term, match, range, and a bool/must combination."),
                 inputSchema={"type": "object",
                              "properties": {
                                  "index": {"type": "string"},
                                  "query": {"type": "object"},
                                  "size":  {"type": "integer", "default": 10},
                              },
                              "required": ["index"]}),
            Tool(name="count_errors",
                 description=("Count ERROR-level log entries in service-logs-* indices, optionally "
                              "filtered to a single service. Returns total + per-service breakdown."),
                 inputSchema={"type": "object",
                              "properties": {"service": {"type": "string"}},
                              "required": []}),
        ]

    @server.call_tool()
    async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
        a = arguments
        if name == "list_indices":
            payload = list_indices_response()
        elif name == "get_mappings":
            payload = get_mappings_response(a.get("index", ""))
        elif name == "search":
            payload = search_response(a.get("index", ""), a.get("query") or {},
                                      int(a.get("size") or 10))
        elif name == "count_errors":
            payload = count_errors_response(a.get("service"))
        else:
            payload = {"error": f"unknown tool {name!r}"}
        return [TextContent(type="text", text=json.dumps(payload, indent=2, default=str))]

    return server


async def _main() -> None:
    server = _make_server()
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


def main() -> None:
    asyncio.run(_main())


if __name__ == "__main__":
    main()
