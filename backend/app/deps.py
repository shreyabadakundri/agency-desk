from dataclasses import dataclass
from typing import Literal

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.auth import decode_access_token
from app.database import get_db
from app.models import AgencyMembership, AgencyRole, Client, ClientPortalAccess, Project, Task, User

security = HTTPBearer()


@dataclass
class AuthContext:
    user: User
    context_type: Literal["agency", "client"]
    agency_id: str
    role: str
    membership_id: str | None = None
    client_id: str | None = None

    @property
    def is_client(self) -> bool:
        return self.context_type == "client"

    @property
    def is_agency_admin(self) -> bool:
        return self.context_type == "agency" and self.role == AgencyRole.agency_admin.value

    @property
    def is_agency_member(self) -> bool:
        return self.context_type == "agency" and self.role == AgencyRole.agency_member.value


def get_current_context(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> AuthContext:
    payload = decode_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    user = db.get(User, payload.get("sub"))
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    context_type = payload.get("context_type")
    agency_id = payload.get("agency_id")
    if not context_type or not agency_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session context")

    if context_type == "agency":
        membership = (
            db.query(AgencyMembership)
            .filter(
                AgencyMembership.user_id == user.id,
                AgencyMembership.agency_id == agency_id,
                AgencyMembership.id == payload.get("membership_id"),
            )
            .first()
        )
        if not membership:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Agency access revoked")
        return AuthContext(
            user=user,
            context_type="agency",
            agency_id=agency_id,
            role=membership.role.value,
            membership_id=membership.id,
        )

    client_id = payload.get("client_id")
    access = (
        db.query(ClientPortalAccess)
        .filter(
            ClientPortalAccess.user_id == user.id,
            ClientPortalAccess.client_id == client_id,
        )
        .first()
    )
    if not access:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Client access revoked")
    client = db.get(Client, client_id)
    if not client or client.agency_id != agency_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Client access revoked")
    return AuthContext(
        user=user,
        context_type="client",
        agency_id=agency_id,
        role="client_user",
        client_id=client_id,
    )


def require_agency(ctx: AuthContext = Depends(get_current_context)) -> AuthContext:
    if ctx.is_client:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Agency access required")
    return ctx


def get_project_for_context(db: Session, ctx: AuthContext, project_id: str) -> Project:
    project = db.get(Project, project_id)
    if not project or project.agency_id != ctx.agency_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    if ctx.is_client:
        if project.client_id != ctx.client_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        return project

    if ctx.is_agency_admin:
        return project

    assigned = any(m.membership_id == ctx.membership_id for m in project.members)
    if not assigned:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


def get_task_for_context(db: Session, ctx: AuthContext, task_id: str) -> Task:
    task = db.get(Task, task_id)
    if not task or task.agency_id != ctx.agency_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    project = get_project_for_context(db, ctx, task.project_id)

    if ctx.is_client and task.is_internal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    return task


def client_visibility_filter(ctx: AuthContext):
    if ctx.is_client:
        return False
    return None
