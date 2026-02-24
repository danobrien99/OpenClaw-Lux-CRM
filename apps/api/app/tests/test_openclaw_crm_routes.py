from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.db.pg.base import Base
from app.db.pg.session import engine
from app.main import app

client = TestClient(app)


def reset_db() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def test_openclaw_routes_require_bearer_token(monkeypatch) -> None:
    reset_db()
    monkeypatch.setenv("OPENCLAW_INTEGRATION_TOKEN", "super-secret-token")
    get_settings.cache_clear()

    no_auth = client.get("/v1/openclaw/crm/dashboard-summary")
    assert no_auth.status_code == 401

    bad_auth = client.get(
        "/v1/openclaw/crm/dashboard-summary",
        headers={"Authorization": "Bearer wrong-token"},
    )
    assert bad_auth.status_code == 401


def test_openclaw_crm_flow(monkeypatch) -> None:
    reset_db()
    monkeypatch.setenv("OPENCLAW_INTEGRATION_TOKEN", "super-secret-token")
    get_settings.cache_clear()
    auth = {"Authorization": "Bearer super-secret-token"}

    agency_client = client.post(
        "/v1/agency/clients",
        json={
            "name": "Northwind Studio",
            "industry": "Retail",
            "primary_contact_name": "Alex",
            "primary_contact_email": "alex@northwind.test",
        },
    )
    assert agency_client.status_code == 200
    client_id = agency_client.json()["client_id"]

    lead = client.post(
        "/v1/openclaw/crm/leads",
        headers=auth,
        json={
            "company_name": "Northwind Studio",
            "contact_name": "Alex",
            "contact_email": "alex@northwind.test",
            "source": "chat",
            "estimated_budget": 9000,
        },
    )
    assert lead.status_code == 200
    lead_id = lead.json()["lead_id"]

    created_project = client.post(
        "/v1/openclaw/crm/projects",
        headers=auth,
        json={
            "client_id": client_id,
            "name": "Website Refresh",
            "service_line": "web",
            "stage": "planning",
            "budget": 12000,
        },
    )
    assert created_project.status_code == 200
    project_id = created_project.json()["project_id"]

    patched_project = client.patch(
        f"/v1/openclaw/crm/projects/{project_id}",
        headers=auth,
        json={"stage": "execution", "status": "active"},
    )
    assert patched_project.status_code == 200
    assert patched_project.json()["stage"] == "execution"

    due_today = datetime.now(UTC).isoformat()
    follow_up = client.post(
        "/v1/openclaw/crm/follow-ups",
        headers=auth,
        json={"lead_id": lead_id, "due_on": due_today, "channel": "email"},
    )
    assert follow_up.status_code == 200

    due_tomorrow = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    follow_up_2 = client.post(
        "/v1/openclaw/crm/follow-ups",
        headers=auth,
        json={"lead_id": lead_id, "due_on": due_tomorrow, "channel": "phone"},
    )
    assert follow_up_2.status_code == 200

    listed_due_today = client.get("/v1/openclaw/crm/follow-ups?due=today", headers=auth)
    assert listed_due_today.status_code == 200
    assert len(listed_due_today.json()["items"]) == 1

    summary = client.get("/v1/openclaw/crm/dashboard-summary", headers=auth)
    assert summary.status_code == 200
    summary_payload = summary.json()
    assert summary_payload["leads_total"] == 1
    assert summary_payload["active_projects"] == 1
    assert summary_payload["open_follow_ups"] == 2
    assert summary_payload["due_today_follow_ups"] == 1
