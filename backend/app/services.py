import os
import secrets
import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    AgencyMembership,
    ClientInvite,
    FileAttachment,
    InviteStatus,
    ProjectMember,
    Task,
)


def generate_invite_token() -> str:
    return secrets.token_urlsafe(32)


def upsert_client_invite(db: Session, client_id: str, email: str) -> ClientInvite:
    """Resending an invite refreshes the token instead of creating a duplicate."""
    existing = (
        db.query(ClientInvite)
        .filter(
            ClientInvite.client_id == client_id,
            ClientInvite.email == email,
            ClientInvite.status == InviteStatus.pending,
        )
        .first()
    )
    if existing:
        existing.token = generate_invite_token()
        db.commit()
        db.refresh(existing)
        return existing

    invite = ClientInvite(
        client_id=client_id,
        email=email.lower(),
        token=generate_invite_token(),
        status=InviteStatus.pending,
    )
    db.add(invite)
    db.commit()
    db.refresh(invite)
    return invite


def unassign_member_from_project_tasks(db: Session, project_id: str, membership_id: str) -> int:
    """When a member is removed from a project, clear their task assignments in that project."""
    tasks = (
        db.query(Task)
        .filter(Task.project_id == project_id, Task.assignee_membership_id == membership_id)
        .all()
    )
    for task in tasks:
        task.assignee_membership_id = None
    db.commit()
    return len(tasks)


def remove_project_member(db: Session, project_id: str, membership_id: str) -> None:
    member = (
        db.query(ProjectMember)
        .filter(ProjectMember.project_id == project_id, ProjectMember.membership_id == membership_id)
        .first()
    )
    if not member:
        return
    unassign_member_from_project_tasks(db, project_id, membership_id)
    db.delete(member)
    db.commit()


def save_upload_file(content: bytes, original_filename: str) -> str:
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(original_filename).suffix
    stored_name = f"{uuid.uuid4()}{ext}"
    path = upload_dir / stored_name
    path.write_bytes(content)
    return stored_name


def delete_upload_file(stored_name: str) -> None:
    path = Path(settings.upload_dir) / stored_name
    if path.exists():
        os.remove(path)


def membership_in_agency(db: Session, membership_id: str, agency_id: str) -> AgencyMembership | None:
    return (
        db.query(AgencyMembership)
        .filter(AgencyMembership.id == membership_id, AgencyMembership.agency_id == agency_id)
        .first()
    )


def validate_project_assignee(db: Session, project_id: str, agency_id: str, membership_id: str) -> None:
    from fastapi import HTTPException

    membership = membership_in_agency(db, membership_id, agency_id)
    if not membership:
        raise HTTPException(status_code=400, detail="Assignee must belong to this agency")
    on_project = (
        db.query(ProjectMember)
        .filter(ProjectMember.project_id == project_id, ProjectMember.membership_id == membership_id)
        .first()
    )
    if not on_project:
        raise HTTPException(status_code=400, detail="Assignee must be assigned to this project")


def create_file_attachment(
    db: Session,
    *,
    task: Task,
    user_id: str,
    filename: str,
    stored_name: str,
    is_internal: bool,
) -> FileAttachment:
    attachment = FileAttachment(
        task_id=task.id,
        agency_id=task.agency_id,
        uploaded_by_user_id=user_id,
        filename=filename,
        stored_name=stored_name,
        is_internal=is_internal,
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return attachment
