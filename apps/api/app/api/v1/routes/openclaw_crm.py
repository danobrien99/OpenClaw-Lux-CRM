from __future__ import annotations

from datetime import UTC, date, datetime, time

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db, require_openclaw_auth
from app.api.v1.schemas import (
    AgencyLeadCreate,
    AgencyLeadItem,
    AgencyProjectCreate,
    AgencyProjectItem,
    OpenClawDashboardSummary,
    OpenClawFollowUpCreate,
    OpenClawFollowUpItem,
    OpenClawFollowUpListResponse,
    OpenClawProjectUpsert,
)
from app.db.pg.models import AgencyFollowUp, AgencyLead, AgencyProject, AgencyProposal

router = APIRouter(prefix="/openclaw/crm", tags=["openclaw-crm"], dependencies=[Depends(require_openclaw_auth)])


@router.post("/leads", response_model=AgencyLeadItem)
def openclaw_create_lead(payload: AgencyLeadCreate, db: Session = Depends(get_db)) -> AgencyLeadItem:
    lead = AgencyLead(**payload.model_dump())
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return AgencyLeadItem.model_validate(lead, from_attributes=True)


@router.post("/projects", response_model=AgencyProjectItem)
def openclaw_create_project(payload: AgencyProjectCreate, db: Session = Depends(get_db)) -> AgencyProjectItem:
    project = AgencyProject(**payload.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return AgencyProjectItem.model_validate(project, from_attributes=True)


@router.patch("/projects/{project_id}", response_model=AgencyProjectItem)
def openclaw_update_project(project_id: str, payload: OpenClawProjectUpsert, db: Session = Depends(get_db)) -> AgencyProjectItem:
    project = db.get(AgencyProject, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    update_data = payload.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No project fields provided")

    for key, value in update_data.items():
        setattr(project, key, value)

    db.add(project)
    db.commit()
    db.refresh(project)
    return AgencyProjectItem.model_validate(project, from_attributes=True)


@router.post("/follow-ups", response_model=OpenClawFollowUpItem)
def openclaw_create_follow_up(payload: OpenClawFollowUpCreate, db: Session = Depends(get_db)) -> OpenClawFollowUpItem:
    lead = db.get(AgencyLead, payload.lead_id)
    if lead is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found")

    follow_up = AgencyFollowUp(**payload.model_dump())
    db.add(follow_up)
    db.commit()
    db.refresh(follow_up)
    return OpenClawFollowUpItem.model_validate(follow_up, from_attributes=True)


@router.get("/follow-ups", response_model=OpenClawFollowUpListResponse)
def openclaw_list_follow_ups(
    due: str = Query(default="all", pattern="^(all|today)$"),
    db: Session = Depends(get_db),
) -> OpenClawFollowUpListResponse:
    query = select(AgencyFollowUp)

    if due == "today":
        today = datetime.now(UTC).date()
        start = datetime.combine(today, time.min).replace(tzinfo=UTC)
        end = datetime.combine(today, time.max).replace(tzinfo=UTC)
        query = query.where(AgencyFollowUp.due_on >= start, AgencyFollowUp.due_on <= end)

    items = db.scalars(query.order_by(AgencyFollowUp.due_on.asc())).all()
    return OpenClawFollowUpListResponse(items=[OpenClawFollowUpItem.model_validate(item, from_attributes=True) for item in items])


@router.get("/dashboard-summary", response_model=OpenClawDashboardSummary)
def openclaw_dashboard_summary(db: Session = Depends(get_db)) -> OpenClawDashboardSummary:
    now = datetime.now(UTC)
    today = now.date()
    start = datetime.combine(today, time.min).replace(tzinfo=UTC)
    end = datetime.combine(today, time.max).replace(tzinfo=UTC)

    return OpenClawDashboardSummary(
        asof=now,
        leads_total=db.scalar(select(func.count()).select_from(AgencyLead)) or 0,
        active_projects=db.scalar(select(func.count()).select_from(AgencyProject).where(AgencyProject.status == "active")) or 0,
        open_follow_ups=db.scalar(select(func.count()).select_from(AgencyFollowUp).where(AgencyFollowUp.completed.is_(False))) or 0,
        due_today_follow_ups=db.scalar(
            select(func.count())
            .select_from(AgencyFollowUp)
            .where(AgencyFollowUp.completed.is_(False), AgencyFollowUp.due_on >= start, AgencyFollowUp.due_on <= end)
        )
        or 0,
        overdue_follow_ups=db.scalar(
            select(func.count()).select_from(AgencyFollowUp).where(AgencyFollowUp.completed.is_(False), AgencyFollowUp.due_on < now)
        )
        or 0,
        pipeline_value=float(db.scalar(select(func.coalesce(func.sum(AgencyProposal.amount), 0.0))) or 0.0),
    )
