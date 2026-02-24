from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db
from app.api.v1.schemas import (
    AgencyClientCreate,
    AgencyClientItem,
    AgencyDashboardMetrics,
    AgencyDashboardResponse,
    AgencyLeadCreate,
    AgencyLeadItem,
    AgencyProjectCreate,
    AgencyProjectItem,
    AgencyProposalCreate,
    AgencyProposalItem,
    AgencyTaskCreate,
    AgencyTaskItem,
)
from app.db.pg.models import (
    AgencyClient,
    AgencyContract,
    AgencyFollowUp,
    AgencyLead,
    AgencyProject,
    AgencyProposal,
    AgencyTask,
)

router = APIRouter(prefix="/agency", tags=["agency"])


@router.post("/leads", response_model=AgencyLeadItem)
def create_lead(payload: AgencyLeadCreate, db: Session = Depends(get_db)) -> AgencyLeadItem:
    lead = AgencyLead(**payload.model_dump())
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return AgencyLeadItem.model_validate(lead, from_attributes=True)


@router.post("/clients", response_model=AgencyClientItem)
def create_client(payload: AgencyClientCreate, db: Session = Depends(get_db)) -> AgencyClientItem:
    client = AgencyClient(**payload.model_dump())
    db.add(client)
    db.commit()
    db.refresh(client)
    return AgencyClientItem.model_validate(client, from_attributes=True)


@router.post("/projects", response_model=AgencyProjectItem)
def create_project(payload: AgencyProjectCreate, db: Session = Depends(get_db)) -> AgencyProjectItem:
    project = AgencyProject(**payload.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return AgencyProjectItem.model_validate(project, from_attributes=True)


@router.post("/proposals", response_model=AgencyProposalItem)
def create_proposal(payload: AgencyProposalCreate, db: Session = Depends(get_db)) -> AgencyProposalItem:
    proposal = AgencyProposal(**payload.model_dump())
    db.add(proposal)
    db.commit()
    db.refresh(proposal)
    return AgencyProposalItem.model_validate(proposal, from_attributes=True)


@router.post("/tasks", response_model=AgencyTaskItem)
def create_task(payload: AgencyTaskCreate, db: Session = Depends(get_db)) -> AgencyTaskItem:
    task = AgencyTask(**payload.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return AgencyTaskItem.model_validate(task, from_attributes=True)


@router.get("/dashboard", response_model=AgencyDashboardResponse)
def dashboard(db: Session = Depends(get_db)) -> AgencyDashboardResponse:
    leads = db.scalars(select(AgencyLead).order_by(AgencyLead.created_at.desc()).limit(12)).all()
    clients = db.scalars(select(AgencyClient).order_by(AgencyClient.created_at.desc()).limit(12)).all()
    projects = db.scalars(select(AgencyProject).order_by(AgencyProject.created_at.desc()).limit(12)).all()
    proposals = db.scalars(select(AgencyProposal).order_by(AgencyProposal.sent_on.desc().nullslast()).limit(12)).all()
    tasks = db.scalars(select(AgencyTask).order_by(AgencyTask.due_on.asc().nullsfirst()).limit(12)).all()

    lead_stage_rows = db.execute(select(AgencyLead.stage, func.count()).group_by(AgencyLead.stage)).all()
    leads_by_stage = {stage: count for stage, count in lead_stage_rows}

    metrics = AgencyDashboardMetrics(
        leads_total=db.scalar(select(func.count()).select_from(AgencyLead)) or 0,
        leads_by_stage=leads_by_stage,
        clients_total=db.scalar(select(func.count()).select_from(AgencyClient)) or 0,
        active_projects=db.scalar(select(func.count()).select_from(AgencyProject).where(AgencyProject.status == "active")) or 0,
        pipeline_value=float(db.scalar(select(func.coalesce(func.sum(AgencyProposal.amount), 0.0))) or 0.0),
        proposals_outstanding=db.scalar(
            select(func.count()).select_from(AgencyProposal).where(AgencyProposal.status.in_(["draft", "sent", "revision_requested"]))
        )
        or 0,
        contracts_pending=db.scalar(
            select(func.count()).select_from(AgencyContract).where(AgencyContract.status.in_(["pending_signature", "in_review"]))
        )
        or 0,
        open_tasks=db.scalar(select(func.count()).select_from(AgencyTask).where(AgencyTask.status.in_(["open", "in_progress"]))) or 0,
        overdue_follow_ups=db.scalar(
            select(func.count())
            .select_from(AgencyFollowUp)
            .where(AgencyFollowUp.completed.is_(False), AgencyFollowUp.due_on < datetime.now(UTC))
        )
        or 0,
    )

    return AgencyDashboardResponse(
        asof=datetime.now(UTC),
        metrics=metrics,
        leads=[AgencyLeadItem.model_validate(item, from_attributes=True) for item in leads],
        clients=[AgencyClientItem.model_validate(item, from_attributes=True) for item in clients],
        projects=[AgencyProjectItem.model_validate(item, from_attributes=True) for item in projects],
        proposals=[AgencyProposalItem.model_validate(item, from_attributes=True) for item in proposals],
        tasks=[AgencyTaskItem.model_validate(item, from_attributes=True) for item in tasks],
    )
