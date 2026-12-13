# AI Facility & Incident Management Assistant

**Live app:** https://incident-assistant-sidharth.streamlit.app
**Backend API docs:** https://incident-assistant-api-eaca.onrender.com/docs

A Streamlit chatbot where users report facility issues and manage incidents in natural language.
An LLM with **tool/function calling** extracts the details, the backend classifies the incident,
assigns a priority and maintenance team, and stores everything in **PostgreSQL**.

- **Frontend:** Streamlit (chatbot page + dashboard with search/filter/update)
- **Backend:** FastAPI (routers → services → repositories → SQLAlchemy models)
- **LLM:** Google Gemini, called through its OpenAI-compatible endpoint with the OpenAI Python SDK (function calling)
- **Database:** PostgreSQL on Neon (SQLite is used automatically if `DATABASE_URL` is not set, for quick local runs)
- **Hosting:** Streamlit Community Cloud (frontend), Render (backend), Neon (database)

## LLM configuration

The deployed app uses **Gemini** through its OpenAI-compatible API. The model is chosen only by
environment variables (`LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`), so the application logic does not
depend on the provider. Any OpenAI-compatible provider with tool calling (OpenAI, or an open-source
model such as Llama on Groq) can be used by changing those three values.
One Gemini-specific detail: `llm_service.py` passes `reasoning_effort="low"` and appends the model's
tool-call message as returned (Gemini 3 needs its thought signature sent back). For other providers,
remove the `reasoning_effort` argument.

## Architecture

```
Streamlit (frontend/)  ──HTTP──►  FastAPI (backend/app)
                                   ├─ routers/       incidents.py, chat.py
                                   ├─ services/      incident_service, classifier_service, llm_service
                                   ├─ tools/         tool schemas + executor used by the LLM
                                   ├─ repositories/  all DB queries
                                   ├─ models/ schemas/ core/
                                   └─► PostgreSQL
```

Chat flow: user message → `/chat` → LLM decides which tool to call (`create_incident`,
`get_incident`, `search_incidents`, `update_incident`) → tool runs through the same service layer
the REST API uses → result goes back to the LLM → final reply. Every incident operation uses real DB records.

**Classification:** the LLM suggests an issue type and priority. `classifier_service` validates them,
maps issue type → team (e.g. plumbing → Plumbing Team), and forces `critical` for safety keywords
(fire, smoke, sparks, flooding, injury...).

## Local setup

```bash
# 1. Backend
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # fill DATABASE_URL, LLM_API_KEY, LLM_BASE_URL, LLM_MODEL
uvicorn app.main:app --reload --port 8000

# 2. Frontend (new terminal)
cd frontend
pip install -r requirements.txt
BACKEND_URL=http://localhost:8000 streamlit run app.py   # Windows PowerShell: $env:BACKEND_URL="http://localhost:8000"
```

Tables are created automatically on backend startup. API docs: http://localhost:8000/docs

## Tests

```bash
cd backend && pip install pytest httpx && pytest
```

## Deployment

1. **Database:** create a free PostgreSQL on Neon or Supabase and copy the connection string
   (end it at `?sslmode=require`).
2. **Backend (Render → Web Service):** root directory `backend`, build `pip install -r requirements.txt`,
   start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
   Environment variables: `DATABASE_URL`, `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, `PYTHON_VERSION=3.12.8`.
3. **Frontend (Streamlit Community Cloud):** repo = this repo, main file `frontend/app.py`.
   In *Advanced settings → Secrets* add: `BACKEND_URL = "https://<your-backend>.onrender.com"`.

Note: free Render instances sleep when idle, so the first request can take up to a minute.

## Usage

Chatbot page examples:
- "The AC in Block B 2nd floor is not working" → creates an incident, assigns HVAC Team
- "Water leaking from the ceiling in the cafeteria" → high priority, Plumbing Team
- "Sparks coming from a socket in Lab 3" → critical, Electrical Team
- "Show all high priority open incidents"
- "What is the status of INC-0001?"
- "Mark INC-0001 as resolved"

Dashboard page: summary metrics and charts, search box (text, location or ticket id),
filters (status, priority, issue type), and a form to update status/priority.

## REST endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/incidents` | create (auto classify) |
| GET | `/incidents` | list with `q, status, priority, issue_type, team, location` |
| GET | `/incidents/{id}` | retrieve one |
| PATCH | `/incidents/{id}` | update |
| GET | `/incidents/stats/summary` | counts for dashboard |
| POST | `/chat` | chatbot with tool calling |