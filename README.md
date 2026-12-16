# Product SQL Agent

A local agent that answers natural-language questions about a PostgreSQL product database.

![Demo](images/demo_AI_SQLAgent.gif)

**Stack:** PostgreSQL (locally installed) · MCP server (Python, FastMCP) · LangGraph agent with Claude Haiku · FastAPI · React (Vite)

```
React (:5173) → FastAPI (:8000) → LangGraph agent → Claude Haiku (Anthropic API)
                                        │ MCP (stdio)
                                        ▼
                              MCP server (Python) → PostgreSQL (local, read-only role)
```

## How It Works

Example question: *"Which three products generated the most revenue?"*

## Frontends

Two frontends use the same backend endpoint `POST /ask`:

| Frontend | Technology | Location | Purpose |
|---|---|---|---|
| Web app | React (Vite, TypeScript) | `frontend/` | Browser-based access from any device on the network |
| Desktop apps | WPF (C#, .NET 8) | `desktop/ProductSqlSuite/` | Windows client with product entry and chat |

React suits browser-based applications that many users access. WPF suits Windows tools that run on a local PC and need no browser. The backend stays unchanged, which shows that the API does not depend on the frontend.

The WPF product editor writes directly to the database with the role `sql_writer`. It does not use the LLM. The chat app only calls the backend and holds no database credentials.

### Frontend (React, `frontend/src/App.tsx`)

1. **Input:** You type the question. `setQuestion` stores the text in React state.
2. **Submit:** Clicking "Fragen" runs `ask()`. It sets `loading = true`, which shows "Denke nach…", and clears previous errors.
3. **HTTP request:** `fetch` sends `POST http://localhost:8000/ask` with the body `{"question": "..."}`.


## Multiple LLM Providers

The agent can use three LLM providers. You choose one per request with the dropdown in the React UI, or with the `provider` field in the `/ask` request.

| Provider | Default model | Data leaves the machine | Setup |
|---|---|---|---|
| Anthropic | `claude-haiku-5-5` | Yes (Anthropic API) | `ANTHROPIC_API_KEY` |
| Hugging Face | `meta-llama/Llama-3.3-70B-Instruct` | Yes (Hugging Face Inference Router) | `HF_TOKEN`, accept the Llama license on the model page |
| Ollama | `llama3.1` | No, runs locally | `ollama pull llama3.1`, Ollama running |

Optional variables: `ANTHROPIC_MODEL`, `HF_MODEL`, `OLLAMA_MODEL`, `OLLAMA_URL`.

Each answer shows the provider and model that produced it.

**Privacy:** With a cloud provider, the question, the generated SQL and the query results are sent to that provider. Only Ollama keeps all data on the machine. In local voice mode the audio stays local, but the text still goes to the selected LLM.

### Evaluation by provider

| Provider | Execution accuracy | Guard tests | Notes |
|---|---|---|---|
| Anthropic (Claude Haiku) | [ ] | [ ] | [ ] |
| Hugging Face (Llama 3.3 70B) | [ ] | [ ] | [ ] |
| Ollama (llama3.1) | [ ] | [ ] | [ ] |

Scoring: numbers are compared to two decimals, monthly dates at month level (YYYY-MM), text case-insensitively. Q8 fails by design: the agent returns all categories instead of the top one.

### Backend entry point (FastAPI, `agent/api.py`)

4. **CORS check:** The browser first sends an `OPTIONS` request. `CORSMiddleware` allows `localhost:5173`, so the actual request goes through.
5. **Endpoint:** `ask(body)` takes the question and passes it to the graph as a `HumanMessage`:
   `state["graph"].ainvoke({"messages": [HumanMessage(...)]}, {"recursion_limit": 12})`

The graph and the MCP connection are built once at startup (`lifespan`). The MCP server `mcp_server/server.py` runs as its own process, and its tools `describe_schema` and `query` are loaded.

### Agent loop (LangGraph, `agent/graph.py`)

The graph has two nodes: `agent` (the model) and `tools` (the MCP tools). The loop runs until the model stops calling tools.

6. **Model call:** The `agent` node runs `call_model`. Claude Haiku receives the system prompt, the instructions for how to proceed, and the question.
7. **Decision:** Haiku usually responds with a tool call, typically `describe_schema` first. `tools_condition` detects the call and routes to `tools`.
8. **Tool execution:** `ToolNode` calls the MCP server over stdio. `describe_schema` reads the tables from `information_schema` and returns them as text.
9. **Back to the model:** The result returns to the `agent` node as a `ToolMessage`. Haiku now knows the schema.
10. **SQL generation:** Haiku calls `query` with a SQL statement as the argument.
11. **Safety check:** In the MCP server, `is_safe()` checks the statement. Only a single `SELECT` or `WITH` query is allowed.
12. **Execution:** `run_query()` runs the statement under the `sql_readonly` role. The timeout is 5 seconds, and at most 100 rows are read. The result returns as JSON: `{"columns": [...], "rows": [...]}`.
13. **Error case:** If the query fails, the server returns `{"error": "..."}`. Haiku sees the error and corrects the query. This repeats until it succeeds or the step limit of 12 is reached.
14. **Answer:** When no more tools are called, Haiku writes the answer. `tools_condition` routes to `END`.

### Response to the frontend (`agent/api.py`)

15. **Extraction:** `extract_result()` searches the message history for the last `query` call. It stores that SQL and parses the matching `ToolMessage` as the table. Error objects are ignored, so only real result tables are shown.
16. **Response JSON:** The endpoint returns `{"answer": ..., "sql": ..., "table": ...}`.

### Display (React)

17. **State update:** `setResult(await res.json())` stores the response, and `loading` is set back to `false`.
18. **Rendering:** The interface shows three parts:
    - the answer text (`result.answer`)
    - the SQL in an expandable `<details>` block
    - the result table, with column headers and rows

## Project Structure

```
product-sql-agent/
├── README.md
├── .env.example
├── requirements.txt          # Python backend
├── db/                       # PostgreSQL scripts (01 to 04)
├── common/                   # shared SQL helpers (Python)
├── mcp_server/               # MCP server (Python)
├── agent/                    # LangGraph agent and FastAPI API (Python)
├── frontend/                 # React web frontend (Vite, TypeScript)
└── desktop/
    └── ProductSqlSuite/      # WPF desktop apps (C#, .NET 8)
        ├── Common/
        ├── ProductEditor/
        └── SqlChat/
```



## Skills Demonstrated

| Area | What this project shows |
|---|---|
| AI agents | LangGraph state graph with a model node, a tool node, conditional routing, and a step limit (`recursion_limit`) |
| LLM integration | Claude Haiku via LangChain (`langchain-anthropic`), system prompt design, tool selection by the model, model-specific configuration (no `temperature` for `claude-haiku-5-5`) |
| Model Context Protocol | Own MCP server with FastMCP (tools `describe_schema`, `query`, `chart_query`), stdio transport, MCP client via `langchain-mcp-adapters`, tool results with structured content |
| Data visualization | Server-side chart rendering with matplotlib (bar, line, pie), column validation before plotting, images stored as files and passed as Base64 to the frontend |
| Evaluation | Execution-accuracy test with reference SQL, guard tests that check database state, order-insensitive result comparison, documented scoring rules |
| Debugging across layers | Diagnosis of message content formats (LangChain content blocks), CORS, connection string formats (URI vs. Npgsql key/value), React render errors |
| Python backend | FastAPI with lifespan management, CORS, Pydantic models, async endpoints, environment configuration |
| SQL and PostgreSQL | Schema design, seed data generation, least-privilege roles, `information_schema` introspection, statement timeouts |
| Security and governance | Layered controls for LLM-generated SQL, risk assessment, logging concept, mapping to ISO/IEC 42001 (see `docs/governance.md`) |
| Frontend (web) | React with TypeScript, Vite, state handling for asynchronous requests, rendering of dynamic tables |
| Desktop (Windows) | C# and .NET 8, WPF with MVVM, data binding, commands, `INotifyPropertyChanged`, starting a second application from the UI |
| Data access (.NET) | Npgsql with parameterized queries, `DataTable` binding for dynamic result sets |
| Architecture | Separation of concerns across layers, shared library, one API consumed by two frontends |
| Configuration | Environment variables and secrets, no credentials in source code, separate database roles per application |
| Deployment planning | Analysis of hosting options (local vs. Hugging Face Spaces), cloud database requirements, public API protection with API keys |
| Developer tooling | PowerShell and `setx`, .NET SDK and Visual Studio, Python virtual environments, `robocopy` for project restructuring |

**Status:** Execution accuracy 16/17 (94 %) in the latest run; final scorer, 3 runs: [Ergebnis eintragen].
Guard tests 3/3 in every run.

Scoring: numbers are compared to two decimals, monthly dates at month level (YYYY-MM),
text case-insensitively. Q8 fails by design: the agent returns all categories
instead of the top one, and the strict scorer counts this as a failure.

## Setup

### 1. Prerequisites
- PostgreSQL 16 (installer from postgresql.org; remember the password for the `postgres` user; port 5432)
- Python 3.11+
- Node.js 20+
- Anthropic API key

### 2. Create the database
Run these from the project folder. On Windows, use the full path to `psql.exe` if needed (e.g. `"C:\Program Files\PostgreSQL\16\bin\psql.exe"`).

```bash
psql -U postgres -c "CREATE DATABASE products;"
psql -U postgres -d products -f db/01_schema.sql
psql -U postgres -d products -f db/02_seed.sql
psql -U postgres -d products -f db/03_roles.sql
```

Note: roles are server-wide. If `03_roles.sql` reports that `sql_readonly` already exists, this is harmless.

### 3. Environment variables
Copy `.env.example` to `.env` and adjust it:

```
ANTHROPIC_API_KEY=sk-ant-...
ANTHROPIC_MODEL=claude-haiku-5-5
PG_DSN=postgresql://sql_readonly:readonly_pw@localhost:5432/products
```

Never commit `.env` (it is listed in `.gitignore`).

### 4. Python environment and backend
```bash
python -m venv .venv
# Windows:     .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn agent.api:app --reload --port 8000
```

### 5. Frontend
In a second terminal:
```bash
cd frontend
npm install
npm run dev
```
Then open http://localhost:5173.

### 6. Test questions
- Which three products generated the most revenue?
- What was the revenue per category?
- How many products have fewer than 50 units in stock?
- How did monthly revenue develop in 2025?

## Security
- The agent connects only as the `sql_readonly` role (SELECT only).
- Every query is also checked by `is_safe()` (one statement, only SELECT/WITH, no DDL/DML keywords).
- `statement_timeout` (5 s) and the row limit (100) cap the load.
- `recursion_limit` in the graph caps the number of agent steps.

See [docs/governance.md](docs/governance.md) for risks, controls, and evaluation.
