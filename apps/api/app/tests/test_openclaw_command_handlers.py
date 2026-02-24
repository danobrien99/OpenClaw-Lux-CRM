from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.services.openclaw.command_handlers import OpenClawCommandHandler


@pytest.fixture
def handler() -> OpenClawCommandHandler:
    return OpenClawCommandHandler(base_url="http://localhost:8000", bearer_token="test-token")


def test_parse_new_lead_success(handler: OpenClawCommandHandler) -> None:
    parsed = handler.parse("new lead company: Acme, contact: Jane Doe, email: jane@acme.com, budget: 12000")

    assert parsed.clarification is None
    assert parsed.dispatch is not None
    assert parsed.dispatch.method == "POST"
    assert parsed.dispatch.path == "/v1/openclaw/crm/leads"
    assert parsed.dispatch.payload == {
        "company_name": "Acme",
        "contact_name": "Jane Doe",
        "contact_email": "jane@acme.com",
        "estimated_budget": 12000.0,
    }


def test_parse_new_lead_missing_required_fields(handler: OpenClawCommandHandler) -> None:
    parsed = handler.parse("new lead company: Acme")

    assert parsed.dispatch is None
    assert parsed.clarification is not None
    assert "contact name" in parsed.clarification
    assert "contact email" in parsed.clarification


def test_parse_update_project_and_require_changes(handler: OpenClawCommandHandler) -> None:
    missing = handler.parse("update project project_id: proj_123")
    assert missing.dispatch is None
    assert "at least one field" in (missing.clarification or "")

    parsed = handler.parse("update project project_id: proj_123, stage: execution, budget: $45,000")
    assert parsed.dispatch is not None
    assert parsed.dispatch.method == "PATCH"
    assert parsed.dispatch.path == "/v1/openclaw/crm/projects/proj_123"
    assert parsed.dispatch.payload == {"stage": "execution", "budget": 45000.0}


def test_parse_follow_ups_due_today_and_dashboard(handler: OpenClawCommandHandler) -> None:
    due_today = handler.parse("follow-ups due today")
    assert due_today.dispatch is not None
    assert due_today.dispatch.method == "GET"
    assert due_today.dispatch.path == "/v1/openclaw/crm/follow-ups"
    assert due_today.dispatch.query == {"due": "today"}

    dashboard = handler.parse("show pipeline")
    assert dashboard.dispatch is not None
    assert dashboard.dispatch.path == "/v1/openclaw/crm/dashboard-summary"


def test_parse_add_follow_up_supports_tomorrow(handler: OpenClawCommandHandler) -> None:
    now = datetime(2026, 2, 23, 20, 0, tzinfo=UTC)
    parsed = handler.parse("add follow up lead_id: lead_1, due: tomorrow, channel: sms", now=now)

    assert parsed.dispatch is not None
    assert parsed.dispatch.path == "/v1/openclaw/crm/follow-ups"
    assert parsed.dispatch.payload is not None
    assert parsed.dispatch.payload["lead_id"] == "lead_1"
    assert parsed.dispatch.payload["channel"] == "sms"
    assert parsed.dispatch.payload["due_on"].startswith("2026-02-24T20:00:00")


def test_dispatch_calls_expected_route(monkeypatch, handler: OpenClawCommandHandler) -> None:
    captured: dict[str, object] = {}

    class DummyResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, str]:
            return {"status": "ok"}

    class DummyClient:
        def __init__(self, *args, **kwargs):
            captured["init"] = kwargs

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def request(self, method, path, headers=None, json=None, params=None):
            captured["method"] = method
            captured["path"] = path
            captured["headers"] = headers
            captured["json"] = json
            captured["params"] = params
            return DummyResponse()

    monkeypatch.setattr("app.services.openclaw.command_handlers.httpx.Client", DummyClient)

    result = handler.parse_and_dispatch("create project client_id: cli_1, name: Website Refresh, stage: planning")

    assert result["ok"] is True
    assert captured["method"] == "POST"
    assert captured["path"] == "/v1/openclaw/crm/projects"
    assert captured["headers"] == {"Authorization": "Bearer test-token"}
    assert captured["json"] == {"client_id": "cli_1", "name": "Website Refresh", "stage": "planning"}
