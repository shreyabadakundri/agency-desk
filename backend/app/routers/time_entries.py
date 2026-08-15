from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import AuthContext, get_current_context, get_task_for_context, require_agency
from app.models import TimeEntry, User
from app.schemas import TimeEntryCreate, TimeEntryOut

router = APIRouter(tags=["time"])


@router.get("/tasks/{task_id}/time-entries", response_model=list[TimeEntryOut])
def list_time_entries(
    task_id: str,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    get_task_for_context(db, ctx, task_id)
    entries = (
        db.query(TimeEntry)
        .filter(TimeEntry.task_id == task_id, TimeEntry.agency_id == ctx.agency_id)
        .order_by(TimeEntry.entry_date.desc())
        .all()
    )
    result = []
    for e in entries:
        user = db.get(User, e.user_id)
        result.append(
            TimeEntryOut(
                id=e.id,
                task_id=e.task_id,
                duration_hours=e.duration_hours,
                note=e.note,
                entry_date=e.entry_date,
                user_id=e.user_id,
                user_name=user.full_name if user else "Unknown",
            )
        )
    return result


@router.post("/tasks/{task_id}/time-entries", response_model=TimeEntryOut)
def create_time_entry(
    task_id: str,
    body: TimeEntryCreate,
    ctx: AuthContext = Depends(require_agency),
    db: Session = Depends(get_db),
):
    task = get_task_for_context(db, ctx, task_id)
    entry = TimeEntry(
        task_id=task.id,
        agency_id=ctx.agency_id,
        user_id=ctx.user.id,
        duration_hours=body.duration_hours,
        note=body.note,
        entry_date=body.entry_date,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return TimeEntryOut(
        id=entry.id,
        task_id=entry.task_id,
        duration_hours=entry.duration_hours,
        note=entry.note,
        entry_date=entry.entry_date,
        user_id=entry.user_id,
        user_name=ctx.user.full_name,
    )
