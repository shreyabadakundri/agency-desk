from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import AuthContext, get_current_context, get_project_for_context, get_task_for_context, require_agency
from app.models import Task, TaskStatus
from app.schemas import TaskCreate, TaskOut, TaskUpdate
from app.services import membership_in_agency, validate_project_assignee

router = APIRouter(tags=["tasks"])


def _task_query(db: Session, ctx: AuthContext, project_id: str):
    get_project_for_context(db, ctx, project_id)
    query = db.query(Task).filter(Task.project_id == project_id, Task.agency_id == ctx.agency_id)
    if ctx.is_client:
        query = query.filter(Task.is_internal.is_(False))
    return query


@router.get("/projects/{project_id}/tasks", response_model=list[TaskOut])
def list_tasks(
    project_id: str,
    status: TaskStatus | None = None,
    search: str | None = Query(None),
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    query = _task_query(db, ctx, project_id)
    if status:
        query = query.filter(Task.status == status)
    if search:
        query = query.filter(Task.title.ilike(f"%{search}%"))
    return query.order_by(Task.created_at.desc()).all()


@router.post("/projects/{project_id}/tasks", response_model=TaskOut)
def create_task(
    project_id: str,
    body: TaskCreate,
    ctx: AuthContext = Depends(require_agency),
    db: Session = Depends(get_db),
):
    project = get_project_for_context(db, ctx, project_id)
    if body.assignee_membership_id:
        validate_project_assignee(db, project.id, ctx.agency_id, body.assignee_membership_id)
    task = Task(
        project_id=project.id,
        agency_id=ctx.agency_id,
        title=body.title,
        description=body.description,
        status=body.status,
        priority=body.priority,
        assignee_membership_id=body.assignee_membership_id,
        assignee_name=body.assignee_name,
        assignee_designation=body.assignee_designation,
        due_date=body.due_date,
        is_internal=body.is_internal,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("/tasks/{task_id}", response_model=TaskOut)
def get_task(task_id: str, ctx: AuthContext = Depends(get_current_context), db: Session = Depends(get_db)):
    return get_task_for_context(db, ctx, task_id)


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def update_task(
    task_id: str,
    body: TaskUpdate,
    ctx: AuthContext = Depends(require_agency),
    db: Session = Depends(get_db),
):
    task = get_task_for_context(db, ctx, task_id)
    updates = body.model_dump(exclude_unset=True)
    if "assignee_membership_id" in updates and updates["assignee_membership_id"]:
        validate_project_assignee(db, task.project_id, ctx.agency_id, updates["assignee_membership_id"])
    for field, value in updates.items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/tasks/{task_id}")
def delete_task(
    task_id: str,
    ctx: AuthContext = Depends(require_agency),
    db: Session = Depends(get_db),
):
    if not ctx.is_agency_admin:
        raise HTTPException(status_code=403, detail="Admin only")
    task = get_task_for_context(db, ctx, task_id)
    db.delete(task)
    db.commit()
    return {"ok": True}
