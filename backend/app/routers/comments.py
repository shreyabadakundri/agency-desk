from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import AuthContext, get_current_context, get_task_for_context, require_agency
from app.models import Comment, User
from app.schemas import CommentCreate, CommentOut

router = APIRouter(tags=["comments"])


@router.get("/tasks/{task_id}/comments", response_model=list[CommentOut])
def list_comments(
    task_id: str,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    get_task_for_context(db, ctx, task_id)
    query = db.query(Comment).filter(Comment.task_id == task_id, Comment.agency_id == ctx.agency_id)
    if ctx.is_client:
        query = query.filter(Comment.is_internal.is_(False))
    comments = query.order_by(Comment.created_at.asc()).all()
    result = []
    for c in comments:
        author = db.get(User, c.author_user_id)
        result.append(
            CommentOut(
                id=c.id,
                task_id=c.task_id,
                body=c.body,
                is_internal=c.is_internal,
                author_user_id=c.author_user_id,
                author_name=author.full_name if author else "Unknown",
                created_at=c.created_at,
            )
        )
    return result


@router.post("/tasks/{task_id}/comments", response_model=CommentOut)
def create_comment(
    task_id: str,
    body: CommentCreate,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    task = get_task_for_context(db, ctx, task_id)
    if ctx.is_client:
        if body.is_internal:
            raise HTTPException(status_code=403, detail="Clients cannot create internal comments")
        is_internal = False
    else:
        is_internal = body.is_internal

    comment = Comment(
        task_id=task.id,
        agency_id=ctx.agency_id,
        author_user_id=ctx.user.id,
        body=body.body,
        is_internal=is_internal,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return CommentOut(
        id=comment.id,
        task_id=comment.task_id,
        body=comment.body,
        is_internal=comment.is_internal,
        author_user_id=comment.author_user_id,
        author_name=ctx.user.full_name,
        created_at=comment.created_at,
    )
