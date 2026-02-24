from __future__ import annotations

from fastapi.testclient import TestClient

from app.db.pg.base import Base
from app.db.pg.session import engine
from app.main import app

client = TestClient(app)


def reset_db() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def test_agency_dashboard_flow() -> None:
    reset_db()

    lead = client.post(
        "/v1/agency/leads",
        json={
            "company_name": "Aster Interiors",
            "contact_name": "Mila Reed",
            "contact_email": "mila@aster.test",
            "source": "website",
            "estimated_budget": 25000,
            "summary": "Brand refresh + website",
        },
    )
    assert lead.status_code == 200

    created_client = client.post(
        "/v1/agency/clients",
        json={
            "name": "Aster Interiors",
            "industry": "Interior Design",
            "primary_contact_name": "Mila Reed",
            "primary_contact_email": "mila@aster.test",
        },
    )
    assert created_client.status_code == 200
    client_id = created_client.json()["client_id"]

    project = client.post(
        "/v1/agency/projects",
        json={"client_id": client_id, "name": "Brand Refresh", "service_line": "branding", "stage": "creative"},
    )
    assert project.status_code == 200
    project_id = project.json()["project_id"]

    proposal = client.post(
        "/v1/agency/proposals",
        json={"title": "Phase 1 Estimate", "amount": 18000, "project_id": project_id, "status": "sent"},
    )
    assert proposal.status_code == 200

    task = client.post(
        "/v1/agency/tasks",
        json={"title": "Prepare moodboard", "project_id": project_id, "owner": "Sophie", "priority": "high"},
    )
    assert task.status_code == 200

    dashboard = client.get("/v1/agency/dashboard")
    assert dashboard.status_code == 200
    payload = dashboard.json()
    assert payload["metrics"]["leads_total"] == 1
    assert payload["metrics"]["clients_total"] == 1
    assert payload["metrics"]["active_projects"] == 1
    assert payload["metrics"]["pipeline_value"] == 18000
    assert payload["metrics"]["proposals_outstanding"] == 1
    assert payload["metrics"]["open_tasks"] == 1
    assert payload["metrics"]["leads_by_stage"]["new"] == 1
