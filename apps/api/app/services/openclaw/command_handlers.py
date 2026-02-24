from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx


@dataclass(slots=True)
class CommandDispatch:
    method: str
    path: str
    payload: dict[str, Any] | None = None
    query: dict[str, str] | None = None


@dataclass(slots=True)
class CommandParseResult:
    dispatch: CommandDispatch | None = None
    clarification: str | None = None


class OpenClawCommandHandler:
    """Maps chat commands to OpenClaw CRM integration endpoints."""

    def __init__(self, base_url: str, bearer_token: str, timeout: float = 20.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.bearer_token = bearer_token
        self.timeout = timeout

    def parse(self, text: str, *, now: datetime | None = None) -> CommandParseResult:
        raw = text.strip()
        normalized = " ".join(raw.lower().split())
        now = now or datetime.now(UTC)

        if normalized.startswith("new lead"):
            return self._parse_new_lead(raw)
        if normalized.startswith("create project"):
            return self._parse_create_project(raw)
        if normalized.startswith("update project"):
            return self._parse_update_project(raw)
        if normalized.startswith("add follow up") or normalized.startswith("add follow-up"):
            return self._parse_add_follow_up(raw, now=now)
        if normalized in {"follow-ups due today", "follow ups due today", "followups due today"}:
            return CommandParseResult(dispatch=CommandDispatch(method="GET", path="/v1/openclaw/crm/follow-ups", query={"due": "today"}))
        if normalized in {"show pipeline", "dashboard summary"}:
            return CommandParseResult(dispatch=CommandDispatch(method="GET", path="/v1/openclaw/crm/dashboard-summary"))

        return CommandParseResult(clarification="I can help with new lead, create/update project, add follow up, follow-ups due today, or show pipeline.")

    def dispatch(self, parsed: CommandParseResult) -> dict[str, Any]:
        if parsed.clarification:
            return {"ok": False, "clarification": parsed.clarification}
        if not parsed.dispatch:
            return {"ok": False, "clarification": "I could not determine what to do. Please rephrase."}

        req = parsed.dispatch
        headers = {"Authorization": f"Bearer {self.bearer_token}"}
        with httpx.Client(base_url=self.base_url, timeout=self.timeout) as client:
            response = client.request(
                req.method,
                req.path,
                headers=headers,
                json=req.payload,
                params=req.query,
            )
            response.raise_for_status()
            return {"ok": True, "dispatch": req, "data": response.json()}

    def parse_and_dispatch(self, text: str, *, now: datetime | None = None) -> dict[str, Any]:
        return self.dispatch(self.parse(text, now=now))

    def _parse_new_lead(self, raw: str) -> CommandParseResult:
        body = raw[len("new lead") :].strip(" :")
        fields = self._extract_fields(body)
        company_name = fields.get("company") or fields.get("company_name")
        contact_name = fields.get("contact") or fields.get("contact_name") or fields.get("name")
        contact_email = fields.get("email") or fields.get("contact_email")

        missing: list[str] = []
        if not company_name:
            missing.append("company")
        if not contact_name:
            missing.append("contact name")
        if not contact_email:
            missing.append("contact email")

        if missing:
            return CommandParseResult(
                clarification=(
                    "To create a lead, please include "
                    + ", ".join(missing)
                    + ". Example: new lead company: Acme, contact: Jane Doe, email: jane@acme.com"
                )
            )

        payload: dict[str, Any] = {
            "company_name": company_name,
            "contact_name": contact_name,
            "contact_email": contact_email,
        }
        if "source" in fields:
            payload["source"] = fields["source"]
        if "estimated_budget" in fields or "budget" in fields:
            payload["estimated_budget"] = self._to_float(fields.get("estimated_budget") or fields.get("budget"))
        if "summary" in fields:
            payload["summary"] = fields["summary"]

        return CommandParseResult(dispatch=CommandDispatch(method="POST", path="/v1/openclaw/crm/leads", payload=payload))

    def _parse_create_project(self, raw: str) -> CommandParseResult:
        body = raw[len("create project") :].strip(" :")
        fields = self._extract_fields(body)
        client_id = fields.get("client_id") or fields.get("client")
        name = fields.get("name") or fields.get("project") or fields.get("project_name")

        missing: list[str] = []
        if not client_id:
            missing.append("client_id")
        if not name:
            missing.append("project name")
        if missing:
            return CommandParseResult(
                clarification=(
                    "To create a project, please include "
                    + " and ".join(missing)
                    + ". Example: create project client_id: <id>, name: Website Refresh"
                )
            )

        payload: dict[str, Any] = {"client_id": client_id, "name": name}
        if "service_line" in fields:
            payload["service_line"] = fields["service_line"]
        if "stage" in fields:
            payload["stage"] = fields["stage"]
        if "budget" in fields:
            payload["budget"] = self._to_float(fields["budget"])

        return CommandParseResult(dispatch=CommandDispatch(method="POST", path="/v1/openclaw/crm/projects", payload=payload))

    def _parse_update_project(self, raw: str) -> CommandParseResult:
        body = raw[len("update project") :].strip(" :")
        fields = self._extract_fields(body)
        project_id = fields.get("project_id") or fields.get("id")
        if not project_id:
            return CommandParseResult(
                clarification=(
                    "Please include project_id when updating a project. "
                    "Example: update project project_id: <id>, stage: execution"
                )
            )

        payload: dict[str, Any] = {}
        for key in ("client_id", "name", "service_line", "stage", "status", "start_date", "due_date"):
            if key in fields:
                payload[key] = fields[key]
        if "budget" in fields:
            payload["budget"] = self._to_float(fields["budget"])

        if not payload:
            return CommandParseResult(
                clarification=(
                    "Please include at least one field to update (for example: stage, status, budget, or due_date)."
                )
            )

        return CommandParseResult(
            dispatch=CommandDispatch(method="PATCH", path=f"/v1/openclaw/crm/projects/{project_id}", payload=payload)
        )

    def _parse_add_follow_up(self, raw: str, *, now: datetime) -> CommandParseResult:
        body = re.sub(r"^add follow[- ]up", "", raw, flags=re.IGNORECASE).strip(" :")
        fields = self._extract_fields(body)
        lead_id = fields.get("lead_id") or fields.get("lead")
        due_on = self._parse_due_on(fields.get("due_on") or fields.get("due"), now=now)

        missing: list[str] = []
        if not lead_id:
            missing.append("lead_id")
        if not due_on:
            missing.append("due date/time")
        if missing:
            return CommandParseResult(
                clarification=(
                    "To add a follow-up, please include "
                    + " and ".join(missing)
                    + ". Example: add follow up lead_id: <id>, due: tomorrow"
                )
            )

        payload: dict[str, Any] = {"lead_id": lead_id, "due_on": due_on}
        if "channel" in fields:
            payload["channel"] = fields["channel"]

        return CommandParseResult(dispatch=CommandDispatch(method="POST", path="/v1/openclaw/crm/follow-ups", payload=payload))

    @staticmethod
    def _extract_fields(body: str) -> dict[str, str]:
        if not body:
            return {}
        fields: dict[str, str] = {}
        for part in re.split(r"\s*,\s*(?=[a-zA-Z_][a-zA-Z0-9_\-\s]*\s*[:=])", body):
            part = part.strip()
            if not part:
                continue
            if ":" in part:
                key, value = part.split(":", 1)
            elif "=" in part:
                key, value = part.split("=", 1)
            else:
                continue
            fields[key.strip().lower()] = value.strip()
        return fields

    @staticmethod
    def _to_float(raw: str | None) -> float | None:
        if raw is None:
            return None
        cleaned = raw.replace("$", "").replace(",", "").strip()
        if not cleaned:
            return None
        return float(cleaned)

    @staticmethod
    def _parse_due_on(value: str | None, *, now: datetime) -> str | None:
        if not value:
            return None
        normalized = value.strip().lower()
        if normalized == "today":
            due = now
        elif normalized == "tomorrow":
            due = now + timedelta(days=1)
        else:
            try:
                due = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return None
        if due.tzinfo is None:
            due = due.replace(tzinfo=UTC)
        return due.astimezone(UTC).isoformat()
