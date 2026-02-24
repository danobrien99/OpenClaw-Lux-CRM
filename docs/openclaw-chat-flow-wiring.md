# OpenClaw chat-flow wiring examples (Phase 3)

This page shows one practical way to wire chat phrases to Lux CRM OpenClaw routes using `OpenClawCommandHandler`.

## 1) Python handler usage

```python
from app.services.openclaw.command_handlers import OpenClawCommandHandler

handler = OpenClawCommandHandler(
    base_url="http://localhost:8000",
    bearer_token="${OPENCLAW_INTEGRATION_TOKEN}",
)

result = handler.parse_and_dispatch("new lead company: Acme, contact: Jane, email: jane@acme.com")

if not result["ok"]:
    # Send clarification back into chat for missing fields / malformed commands.
    print(result["clarification"])
else:
    print(result["data"])
```

## 2) OpenClaw command trigger examples

Accepted commands (case-insensitive prefixes):

- `new lead ...`
- `create project ...`
- `update project ...`
- `add follow up ...`
- `follow-ups due today`
- `show pipeline`
- `dashboard summary`

## 3) Suggested chat flow

1. User message arrives.
2. Call `handler.parse(message)`.
3. If `clarification` is present, reply with it directly.
4. If `dispatch` is present, call `handler.dispatch(parsed)` and send a concise success/error summary.

## 4) Minimal command formats

- Lead:
  - `new lead company: <name>, contact: <name>, email: <email>`
- Project create:
  - `create project client_id: <id>, name: <project>`
- Project update:
  - `update project project_id: <id>, stage: execution`
- Follow-up:
  - `add follow up lead_id: <id>, due: today|tomorrow|2026-02-24T10:00:00Z`

## 5) Clarification behavior

When required fields are missing, parser returns a friendly clarification prompt with an example rather than failing silently.
