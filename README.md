# Lux CRM Agent (Lux Design Edition)

Smart CRM tailored for a design agency workflow:
- lead intake and pipeline stages
- client profiles
- projects and delivery stages
- proposals / estimates
- contracts and status tracking
- tasks, notes, and follow-ups
- dashboard metrics for agency operations

## Architecture
- **API:** FastAPI (`apps/api`)
- **UI:** Next.js (`apps/ui`)
- **Infra:** Docker Compose (API, worker, Redis, Neo4j, n8n, UI)

## Docker quickstart
1. Copy environment file:
   ```bash
   cp .env.example .env
   ```
2. Start stack:
   ```bash
   docker compose up --build
   ```
3. Open:
   - UI: <http://localhost:3000>
   - API: <http://localhost:8000/v1>
   - Agency dashboard API: <http://localhost:8000/v1/agency/dashboard>

## Local dev (without Docker)
### API
```bash
cd apps/api
pip install -e .[dev]
uvicorn app.main:app --reload --port 8000
```

### UI
```bash
cd apps/ui
npm install
npm run dev
```

## Design-agency CRM endpoints
- `POST /v1/agency/leads`
- `POST /v1/agency/clients`
- `POST /v1/agency/projects`
- `POST /v1/agency/proposals`
- `POST /v1/agency/tasks`
- `GET /v1/agency/dashboard`

The dashboard response includes stage distribution, pipeline value, proposal/contract/task counts, and recent records.

## OpenClaw integration (Phase 2/3)
OpenClaw should call the protected integration routes under `/v1/openclaw/crm`.

### Required config
Set these in `.env` (or your deployment environment):
- `OPENCLAW_INTEGRATION_TOKEN` (required, shared bearer token)
- `NEXT_PUBLIC_API_BASE` / `API_BASE_INTERNAL` as needed for your network path

### OpenClaw-facing endpoints
All require `Authorization: Bearer <OPENCLAW_INTEGRATION_TOKEN>`.

- `POST /v1/openclaw/crm/leads` (create lead)
- `POST /v1/openclaw/crm/projects` (create project)
- `PATCH /v1/openclaw/crm/projects/{project_id}` (update project)
- `POST /v1/openclaw/crm/follow-ups` (create follow-up)
- `GET /v1/openclaw/crm/follow-ups?due=all|today` (list follow-ups, including due today)
- `GET /v1/openclaw/crm/dashboard-summary` (summary metrics for chat)

Command-intent mapping spec:
- `docs/openclaw-command-intents.md`

Command handler + chat-flow wiring examples:
- `app/services/openclaw/command_handlers.py`
- `docs/openclaw-chat-flow-wiring.md`

### Example calls
```bash
TOKEN="replace-with-openclaw-token"

curl -X POST http://localhost:8000/v1/openclaw/crm/leads \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "company_name":"Acme Co",
    "contact_name":"Jamie",
    "contact_email":"jamie@acme.test",
    "source":"chat"
  }'

curl "http://localhost:8000/v1/openclaw/crm/follow-ups?due=today" \
  -H "Authorization: Bearer $TOKEN"

curl http://localhost:8000/v1/openclaw/crm/dashboard-summary \
  -H "Authorization: Bearer $TOKEN"
```

### Verification checklist
1. `OPENCLAW_INTEGRATION_TOKEN` is set and API restarted.
2. Unauthenticated request to `/v1/openclaw/crm/dashboard-summary` returns `401`.
3. Authenticated request returns `200`.
4. Create lead, then create follow-up with that `lead_id`.
5. `GET /v1/openclaw/crm/follow-ups?due=today` returns expected items.
6. `GET /v1/openclaw/crm/dashboard-summary` reflects counts.

## Tests
```bash
cd apps/api
pytest app/tests -q
```
