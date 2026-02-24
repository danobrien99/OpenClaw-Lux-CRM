# OpenClaw ↔ Lux CRM command-intent mapping

This mapping defines how natural chat phrases should map to stable OpenClaw CRM endpoints.

## Auth
All endpoints below require:
- Header: `Authorization: Bearer $OPENCLAW_INTEGRATION_TOKEN`

## Intent map

### 1) New lead
Common phrases:
- "new lead"
- "add a lead"
- "create lead for <company>"

Route:
- `POST /v1/openclaw/crm/leads`

Payload fields:
- `company_name` (required)
- `contact_name` (required)
- `contact_email` (required)
- `source`, `estimated_budget`, `summary`, `next_follow_up_on` (optional)

### 2) Create project
Common phrases:
- "create project"
- "new project for <client>"

Route:
- `POST /v1/openclaw/crm/projects`

Payload fields:
- `client_id`, `name` required
- `service_line`, `stage`, `budget` optional

### 3) Update project
Common phrases:
- "update project"
- "move project to execution"
- "change project budget"

Route:
- `PATCH /v1/openclaw/crm/projects/{project_id}`

Payload fields (all optional):
- `client_id`, `name`, `service_line`, `stage`, `status`, `budget`, `start_date`, `due_date`

### 4) Follow up
Common phrases:
- "add follow up"
- "schedule follow up for tomorrow"

Route:
- `POST /v1/openclaw/crm/follow-ups`

Payload fields:
- `lead_id`, `due_on` required
- `channel`, `completed` optional

### 5) List follow-ups
Common phrases:
- "show follow ups"
- "follow ups due today"

Route:
- `GET /v1/openclaw/crm/follow-ups?due=all|today`

### 6) Show pipeline / dashboard
Common phrases:
- "show pipeline"
- "dashboard summary"
- "how many open follow ups?"

Route:
- `GET /v1/openclaw/crm/dashboard-summary`

Response summary fields:
- `leads_total`
- `active_projects`
- `open_follow_ups`
- `due_today_follow_ups`
- `overdue_follow_ups`
- `pipeline_value`
