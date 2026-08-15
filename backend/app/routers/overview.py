from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import AuthContext, get_current_context
from app.models import FileApprovalStatus, FileAttachment, Project, ProjectMember, Task, TaskStatus, TimeEntry
from app.schemas import OverviewOut

router = APIRouter(tags=["overview"])


@router.get("/overview", response_model=OverviewOut)
def get_overview(ctx: AuthContext = Depends(get_current_context), db: Session = Depends(get_db)):
    query = db.query(Project).filter(Project.agency_id == ctx.agency_id)
    if ctx.is_client:
        query = query.filter(Project.client_id == ctx.client_id)
    elif ctx.is_agency_member:
        query = query.join(ProjectMember).filter(ProjectMember.membership_id == ctx.membership_id)
    projects = query.all()
    project_ids = [p.id for p in projects]

    task_query = db.query(Task).filter(Task.agency_id == ctx.agency_id)
    if project_ids:
        task_query = task_query.filter(Task.project_id.in_(project_ids))
    else:
        task_query = task_query.filter(False)

    if ctx.is_client:
        task_query = task_query.filter(Task.is_internal.is_(False))

    tasks = task_query.all()
    counts = {s.value: 0 for s in TaskStatus}
    for task in tasks:
        counts[task.status.value] += 1

    hours = 0.0
    if project_ids:
        hours_query = (
            db.query(func.coalesce(func.sum(TimeEntry.duration_hours), 0.0))
            .join(Task, TimeEntry.task_id == Task.id)
            .filter(Task.project_id.in_(project_ids), TimeEntry.agency_id == ctx.agency_id)
        )
        if ctx.is_client:
            hours_query = hours_query.filter(Task.is_internal.is_(False))
        hours = float(hours_query.scalar() or 0.0)

    pending_approvals = 0
    if ctx.is_client and project_ids:
        pending_approvals = (
            db.query(FileAttachment)
            .join(Task, FileAttachment.task_id == Task.id)
            .filter(
                Task.project_id.in_(project_ids),
                FileAttachment.agency_id == ctx.agency_id,
                FileAttachment.is_internal.is_(False),
                FileAttachment.approval_status == FileApprovalStatus.pending,
            )
            .count()
        )

    return OverviewOut(
        project_count=len(projects),
        task_count=len(tasks),
        task_counts_by_status=counts,
        total_hours_logged=hours,
        pending_file_approvals=pending_approvals,
        projects=[{"id": p.id, "name": p.name, "client_id": p.client_id} for p in projects],
    )
