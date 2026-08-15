from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import AuthContext, get_current_context, get_project_for_context
from app.models import Task, TaskStatus, TimeEntry
from app.schemas import DashboardOut

router = APIRouter(tags=["dashboard"])


@router.get("/projects/{project_id}/dashboard", response_model=DashboardOut)
def project_dashboard(
    project_id: str,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    project = get_project_for_context(db, ctx, project_id)
    task_query = db.query(Task).filter(Task.project_id == project.id, Task.agency_id == ctx.agency_id)
    if ctx.is_client:
        task_query = task_query.filter(Task.is_internal.is_(False))

    tasks = task_query.all()
    counts = {s.value: 0 for s in TaskStatus}
    for task in tasks:
        counts[task.status.value] += 1

    time_query = (
        db.query(func.coalesce(func.sum(TimeEntry.duration_hours), 0.0))
        .join(Task, TimeEntry.task_id == Task.id)
        .filter(Task.project_id == project.id, TimeEntry.agency_id == ctx.agency_id)
    )
    if ctx.is_client:
        time_query = time_query.filter(Task.is_internal.is_(False))

    total_hours = float(time_query.scalar() or 0.0)

    return DashboardOut(
        task_counts_by_status=counts,
        total_hours_logged=total_hours,
        visible_task_count=len(tasks),
    )
