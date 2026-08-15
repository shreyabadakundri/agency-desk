from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import AuthContext, get_current_context, get_task_for_context, require_agency
from app.models import FileApprovalStatus, FileAttachment
from app.schemas import FileApprovalUpdate, FileOut
from app.services import create_file_attachment, save_upload_file

router = APIRouter(tags=["files"])


@router.get("/tasks/{task_id}/files", response_model=list[FileOut])
def list_files(
    task_id: str,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    get_task_for_context(db, ctx, task_id)
    query = db.query(FileAttachment).filter(
        FileAttachment.task_id == task_id, FileAttachment.agency_id == ctx.agency_id
    )
    if ctx.is_client:
        query = query.filter(FileAttachment.is_internal.is_(False))
    return query.order_by(FileAttachment.created_at.desc()).all()


@router.post("/tasks/{task_id}/files", response_model=FileOut)
async def upload_file(
    task_id: str,
    is_internal: bool = Form(False),
    file: UploadFile = File(...),
    ctx: AuthContext = Depends(require_agency),
    db: Session = Depends(get_db),
):
    task = get_task_for_context(db, ctx, task_id)
    content = await file.read()
    stored_name = save_upload_file(content, file.filename or "upload.bin")
    attachment = create_file_attachment(
        db,
        task=task,
        user_id=ctx.user.id,
        filename=file.filename or "upload.bin",
        stored_name=stored_name,
        is_internal=is_internal,
    )
    return attachment


@router.patch("/files/{file_id}/approval", response_model=FileOut)
def update_file_approval(
    file_id: str,
    body: FileApprovalUpdate,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    if not ctx.is_client:
        raise HTTPException(status_code=403, detail="Clients only")
    attachment = db.get(FileAttachment, file_id)
    if not attachment or attachment.agency_id != ctx.agency_id:
        raise HTTPException(status_code=404, detail="File not found")
    if attachment.is_internal:
        raise HTTPException(status_code=404, detail="File not found")
    get_task_for_context(db, ctx, attachment.task_id)
    attachment.approval_status = FileApprovalStatus(body.approval_status)
    db.commit()
    db.refresh(attachment)
    return attachment


@router.get("/files/{file_id}/download")
def download_file(
    file_id: str,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    attachment = db.get(FileAttachment, file_id)
    if not attachment or attachment.agency_id != ctx.agency_id:
        raise HTTPException(status_code=404, detail="File not found")
    if ctx.is_client and attachment.is_internal:
        raise HTTPException(status_code=404, detail="File not found")
    get_task_for_context(db, ctx, attachment.task_id)
    path = Path(settings.upload_dir) / attachment.stored_name
    if not path.exists():
        raise HTTPException(status_code=404, detail="File missing on disk")
    return FileResponse(path, filename=attachment.filename)
