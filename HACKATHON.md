# Google Cloud Rapid Agent Hackathon — Elastic partner track submission

Devpost: https://rapid-agent.devpost.com
Deadline: 2026-06-11 14:00 PDT
Track: **Elastic**

This is the fifth substantively-different submission from Mukunda Katta to
this hackathon (rule 7B explicitly allows multiple unique submissions):

- `ragvitals` — RAG drift agent
- `gemini-ops-agent` — production-incident investigator (Dynatrace MCP)
- `gemini-eval-agent` — LLM-evaluation auditor (Arize Phoenix MCP)
- `gemini-data-agent` — NL-to-MongoDB query agent
- `gemini-search-agent` (this entry) — NL-to-Elasticsearch search agent

Different partner, different MCP, different agent goal.

## Rule compliance

| Rule | How we meet it |
|---|---|
| Powered by Gemini | gemini-2.5-flash via Vertex AI |
| Powered by Google Cloud Agent Builder | `google.adk.agents.LlmAgent` (ADK) |
| Integrates a Partner's MCP server | Tool surface matches `@elastic/mcp-server-elasticsearch` (Docker image at `docker.elastic.co/mcp/elasticsearch`); stub for demos, real cluster via env vars |
| Newly created during Contest Period | Repo init 2026-05-18, within May 5 – Jun 11 window |
| Original creation, not extension | Standalone repo |
| OSI license at repo root | Apache 2.0 |
| Runs on web | Streamlit dashboard, Cloud Run deployable |

## Elevator pitch
A Gemini agent that turns plain-English log + product questions into
Elasticsearch queries via the Elastic MCP server, and answers with
counts copied verbatim from the cluster.

## Description
gemini-search-agent treats every search question as a discover-then-query
loop. The agent walks the Elastic MCP tools: `list_indices` to see what's
on the cluster, `get_mappings` to read field types, then `search` (with a
subset of the ES DSL — term, match, range, bool/must) or `count_errors`
for log-level summaries.

A live Vertex AI Gemini call answered "how many ERROR-level logs are
there, and which service is the worst offender?" with: 81 total errors,
search-svc the worst (27 errors), recommendation-svc 21, payment-svc 17.
All numbers were copied verbatim from the count_errors tool output.

## Built with
python, gemini, gemini-2-5, vertex-ai, google-cloud-agent-builder,
agent-development-kit, mcp, model-context-protocol, elastic, elasticsearch,
elastic-mcp, streamlit, google-cloud-run, apache-2

## Try it out
- Code repo: https://github.com/MukundaKatta/gemini-search-agent
- Live demo (Cloud Run): https://gemini-search-agent-1029931682737.us-central1.run.app
- Demo video (YouTube unlisted): https://youtu.be/ZZMm5ujYnJ8
