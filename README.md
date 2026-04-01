# Patent MCP Server with Guardrails

A Python MCP (Model Context Protocol) server that exposes a patent search tool with a multi-stage guardrail pipeline. Built as a learning project to explore MCP server development and the [guardrails-ai](https://github.com/guardrails-ai/guardrails) library.

No real LLM or patent database is used — responses are served from stub data so the focus stays on the guardrail mechanics.

---

## Concepts

### MCP (Model Context Protocol)

MCP is an open protocol that lets LLM applications expose **tools**, **resources**, and **prompts** to AI clients (e.g. Claude Desktop, Claude Code). This server uses the high-level `FastMCP` API from the official Python `mcp` SDK and communicates over **stdio transport**.

When an MCP client calls `search_patents`, the full guardrail pipeline runs before and after the stub search, and the result is returned as a JSON string.

### Guardrails AI

[guardrails-ai](https://github.com/guardrails-ai/guardrails) is a Python framework for adding validation and safety checks to LLM inputs and outputs. The core building blocks used here are:

- **`Validator`** — a class you subclass and implement `validate(value, metadata)` on. Returns `PassResult()` or `FailResult(error_message=..., fix_value=...)`.
- **`Guard`** — a pipeline that chains one or more validators. Call `guard.validate(value)` to run the chain.
- **`OnFailAction`** — controls what happens when a validator returns `FailResult`:
  - `EXCEPTION` — raises `ValidationError` immediately.
  - `FIX` — substitutes `fix_value` from the `FailResult` and continues.

### Guardrail pipeline

```
search_patents(query, max_results)
       │
       ├─[1] Input validation   QueryLengthValidator    EXCEPTION  query: 5–500 chars, not blank
       ├─[2] Range check        MaxResultsValidator     EXCEPTION  max_results: integer 1–20
       ├─[3] PII masking        PIIMaskingValidator     FIX        replace emails/phones → [REDACTED_*]
       ├─[4] Topic moderation   TopicModerationValidator EXCEPTION reject harmful/off-topic queries
       │
       ├── generate_stub_results(clean_query, max_results)
       │
       └─[5] Output filter      OutputContentFilterValidator  EXCEPTION (caught per-item)
                                drop results containing disallowed patterns
       │
       ▼
   JSON response
   {"query_received", "query_used", "result_count", "results"}
   or on failure:
   {"error": "...", "guardrail": "..."}
```

The PII guardrail uses `OnFailAction.FIX`: queries containing emails or phone numbers are **sanitised and allowed through** rather than rejected. The `query_used` field in the response shows the masked version.

---

## Project structure

```
.
├── pyproject.toml
├── README.md
├── src/
│   └── patent_mcp/
│       ├── __init__.py
│       ├── server.py               # FastMCP server + search_patents tool
│       ├── stubs.py                # 12 stub patents + keyword search
│       ├── exceptions.py           # GuardrailViolation exception
│       └── guards/
│           ├── __init__.py
│           ├── input_guard.py      # query length + max_results range
│           ├── pii_guard.py        # email/phone masking (FIX action)
│           ├── topic_guard.py      # harmful keywords + off-topic detection
│           └── output_guard.py     # disallowed content in results
└── tests/
    ├── test_guards.py              # 28 unit tests (guards in isolation)
    └── test_server.py              # 13 integration tests (full tool call)
```

---

## SQLite3 dependency

`guardrails-ai` uses SQLite internally for call tracing and telemetry. This means **the Python interpreter must have the `_sqlite3` C extension available**.

The `_sqlite3` extension is compiled into CPython during installation from source. If Python was compiled without `libsqlite3-dev` present on the system, the extension is silently omitted and `import sqlite3` fails at runtime with:

```
ModuleNotFoundError: No module named '_sqlite3'
```

This is a common issue with **pyenv-managed Python versions** installed before the SQLite development headers were present on the machine. The system-provided Python (installed via the OS package manager) is compiled with all standard dependencies and is not affected.

**Check which Python you have:**

```bash
# Does your Python have sqlite3?
python3 -c "import sqlite3; print('ok')"

# If it fails and you use pyenv, check the version set for this directory:
pyenv version
```

**Fix options:**

| Option | Steps |
|---|---|
| Use the system Python | `which python3` → use `/usr/bin/python3` to create the venv (see setup below) |
| Reinstall via pyenv | Install `libsqlite3-dev` first, then `pyenv install <version>` to recompile |

This project's venv is created with `/usr/bin/python3` (Python 3.13) to avoid the issue.

---

## Setup

**Prerequisites:** the system Python 3 with sqlite3 (see above).

```bash
# 1. Create a virtual environment using the system Python
/usr/bin/python3 -m venv .venv
source .venv/bin/activate

# 2. Install the project and its dependencies
pip install -e ".[dev]"
```

---

## Running the server

### Stdio mode (for use with an MCP client)

```bash
source .venv/bin/activate
patent-mcp
# or equivalently:
python -m patent_mcp.server
```

The server speaks the MCP protocol over stdin/stdout. Connect it to Claude Desktop or another MCP client by adding it to the client's server configuration.

### Interactive mode with MCP Inspector

```bash
source .venv/bin/activate
mcp dev src/patent_mcp/server.py
```

This opens the MCP Inspector in your browser where you can call `search_patents` interactively and see the full request/response including guardrail effects.

---

## Running the tests

```bash
source .venv/bin/activate

# Unit tests — each guardrail in isolation
pytest tests/test_guards.py -v

# Integration tests — full tool call through the server
pytest tests/test_server.py -v

# All tests
pytest tests/ -v
```

Expected output: **41 tests passing**.

### What the tests cover

| Test file | What it tests |
|---|---|
| `test_guards.py` | Each `Guard` object directly: valid inputs pass, boundary values, invalid inputs raise, PII is masked |
| `test_server.py` | End-to-end `search_patents` calls: valid queries return results, guardrail violations return error JSON, PII is masked in `query_used` |

---

## Example tool responses

**Valid query:**
```json
{
  "query_received": "quantum computing error correction",
  "query_used": "quantum computing error correction",
  "result_count": 1,
  "results": [
    {
      "patent_id": "US10000003B2",
      "title": "Quantum computing error correction using surface codes",
      "abstract": "...",
      "assignee": "Quantum Research Labs",
      "filing_date": "2021-03-08"
    }
  ]
}
```

**Query containing PII (email masked, not rejected):**
```json
{
  "query_received": "patents by inventor@lab.org about quantum computing",
  "query_used": "patents by [REDACTED_EMAIL] about quantum computing",
  "result_count": 1,
  "results": [...]
}
```

**Guardrail violation:**
```json
{
  "error": "Query contains disallowed content: 'bomb'.",
  "guardrail": "topic-moderation"
}
```
