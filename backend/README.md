# Court Booking Agent — Backend

FastAPI + LangGraph backend for a court booking agent. The current implementation is a **weather-query agent** scaffolded under the "Court Booking Agent" title — court-booking domain logic has not been added yet.

---

## Tech Stack

| Layer | Technology |
|---|---|
| HTTP framework | FastAPI |
| ASGI server | Uvicorn |
| Agent framework | LangGraph |
| LLM | `google/gemma-3-27b-it` via HuggingFace Inference API |
| LLM integration | `langchain-huggingface`, `langchain-core` |
| Geocoding | `geopy` (Nominatim) |
| Weather data | Open-Meteo (no API key required) |
| Config | `python-dotenv` |
| Validation | Pydantic v2 |
| Python version | 3.10.20 (see `.python-version`) |

---

## Directory Structure

```
backend/
├── .env                        # Environment variables (HF_TOKEN)
├── .python-version             # 3.10.20
├── main.py                     # FastAPI app entry point
├── requirements.txt            # Python dependencies (unpinned)
│
├── apis/
│   ├── router.py               # Top-level APIRouter; mounts sub-routers
│   └── routes/
│       └── agent.py            # /api/agent endpoints (invoke + stream)
│
└── services/
    └── agentic/
        ├── state.py            # AgentState TypedDict (shared graph state)
        ├── nodes.py            # LangGraph node functions (call_model, call_tool, should_continue)
        ├── models/
        │   └── hf_model.py     # HuggingFace LLM bound with tools
        └── check_weather/
            ├── tools.py        # get_weather_forecast LangChain tool
            └── workflow.py     # LangGraph StateGraph definition + compiled graph
```

---

## Architecture

```mermaid
flowchart TD
    Client -->|"POST /api/agent/invoke\nGET /api/agent/stream"| FastAPI

    subgraph api [API Layer]
        FastAPI --> router["apis/router.py"]
        router --> agent_route["apis/routes/agent.py"]
    end

    subgraph graph [LangGraph Graph]
        agent_route -->|"graph.invoke / graph.astream"| llm_node["llm node\nnodes.call_model"]
        llm_node -->|"has tool calls"| tools_node["tools node\nnodes.call_tool"]
        tools_node -->|"ToolMessage"| llm_node
        llm_node -->|"no tool calls"| graphEnd["END"]
    end

    subgraph external [External Services]
        tools_node -->|"geocode"| Nominatim
        tools_node -->|"hourly forecast"| OpenMeteo["Open-Meteo API"]
    end

    llm_node <-->|"HuggingFace Inference API"| HF["google/gemma-3-27b-it"]
```

### Data Flow

**Sync (`POST /api/agent/invoke`)**
1. Request body `{ "message": "Sydney" }` arrives.
2. Route constructs: `"What is the weather in Sydney on <today>?"` as a user message.
3. `graph.invoke(inputs)` runs the full LangGraph cycle synchronously.
4. Returns `{ "response": "<last message content>" }`.

**Streaming (`GET /api/agent/stream?message=Sydney`)**
1. Same prompt construction.
2. `graph.astream(inputs, stream_mode="values")` yields state snapshots after each node.
3. Each snapshot's last message content is emitted as an SSE event (`text/event-stream`).

**LangGraph agent loop**
1. `llm` node: calls the bound HuggingFace model with the current message history.
2. `should_continue`: checks if the last message has tool calls.
   - Yes → route to `tools`.
   - No → route to `END`.
3. `tools` node: executes each tool call, appends `ToolMessage` results to state.
4. Loop back to `llm`.

---

## API Endpoints

### `POST /api/agent/invoke`

Synchronous agent invocation. Waits for the full graph to complete.

**Request**
```json
{ "message": "Sydney" }
```

**Response**
```json
{ "response": "<LLM answer string>" }
```

---

### `GET /api/agent/stream?message=Sydney`

Streaming agent invocation via Server-Sent Events.

**Query param:** `message` — location string

**Response** (`text/event-stream`)
```
 SSE data: <partial content>\n\n
 SSE data: <next content>\n\n
...
```

> Note: each event is prefixed with a literal space before `SSE data:` — this is a known quirk in the current implementation.

---

## Agent State

Defined in `services/agentic/state.py`:

```python
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    number_of_steps: int
```

`add_messages` is a LangGraph reducer that appends new messages rather than replacing the list. `number_of_steps` is defined but **not currently used** by any node or edge.

---

## Weather Tool

`services/agentic/check_weather/tools.py` — `get_weather_forecast`

- **Input schema:** `location: str` (city name), `date: str` (yyyy-mm-dd)
- Geocodes the location with `geopy.Nominatim`
- Fetches hourly `temperature_2m` from `api.open-meteo.com/v1/forecast`
- Returns `{ "2025-01-01T00:00": 22.3, ... }` (time → temperature °C)

---

## Setup & Running

### 1. Environment variables

Create `backend/.env`:
```env
HF_TOKEN=<your_huggingface_token>
```

The token must have access to the `google/gemma-3-27b-it` inference endpoint.

### 2. Install dependencies

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Run the server

```bash
uvicorn main:app --reload
```

Server starts on `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

---

## Key Design Patterns

| Pattern | Where |
|---|---|
| Router composition | `main.py` → `apis/router.py` → `apis/routes/agent.py` |
| LangGraph `StateGraph` | `services/agentic/check_weather/workflow.py` |
| `TypedDict` + `add_messages` reducer | `services/agentic/state.py` |
| Tool-calling loop (LLM → tools → LLM) | `workflow.py` conditional edges |
| Tool bound to model at init | `services/agentic/models/hf_model.py` — `chat.bind_tools(tools)` |
| Pydantic input schemas | `InvokeRequest` in `agent.py`, `SearchInput` in `tools.py` |
| `.env` via `python-dotenv` | Loaded in `hf_model.py` |

---

## Known Issues / TODOs

1. **`tools.py` syntax bug** — `if if loc:` is a double `if` (syntax error); should be `if loc:`.
2. **`tools.py` key error** — `data["hourly"]["temperature_2"]` should be `data["hourly"]["temperature_2m"]`.
3. **`nodes.py` incomplete** — `call_tool` references an undefined `tools` variable; the workflow uses `make_call_tool(tools)` but that function is not defined in `nodes.py`.
4. **`should_continue` always returns `"end"`** — the `"continue"` branch is never taken; tool-calling loop never actually executes.
5. **`number_of_steps` unused** — declared in `AgentState` but never incremented or read.
6. **Unused import** — `AIMessage` imported in `agent.py` but not used.
7. **Unpinned dependencies** — `requirements.txt` has no version pins; add pins for reproducibility.
8. **GET for streaming** — `GET /api/agent/stream` passes the message as a query param; long messages will hit URL length limits. Consider `POST`.
9. **App title vs. implementation** — app is titled "Court Booking Agent" but only implements weather queries. Court-booking workflows are not yet built.
10. **No error handling on HuggingFace calls** — network failures or model errors will surface as unhandled 500s.
