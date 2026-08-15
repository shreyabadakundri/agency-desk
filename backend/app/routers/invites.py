from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import AuthContext, get_project_for_context, require_agency
from app.models import AgencyMembership, Client, ProjectMember
from app.schemas import AddProjectMemberRequest, InviteCreate, InviteOut, ProjectMemberOut
from app.services import remove_project_member, upsert_client_invite

router = APIRouter(tags=["invites"])


@router.post("/clients/{client_id}/invites", response_model=InviteOut)
def create_invite(
    client_id: str,
    body: InviteCreate,
    ctx: AuthContext = Depends(require_agency),
    db: Session = Depends(get_db),
):
    client = db.get(Client, client_id)
    if not client or client.agency_id != ctx.agency_id:
        raise HTTPException(status_code=404, detail="Client not found")
    invite = upsert_client_invite(db, client_id, body.email)
    return invite


@router.get("/projects/{project_id}/members", response_model=list[ProjectMemberOut])
def list_project_members(
    project_id: str,
    ctx: AuthContext = Depends(require_agency),
    db: Session = Depends(get_db),
):
    project = get_project_for_context(db, ctx, project_id)
    result = []
    for pm in project.members:
        membership = db.get(AgencyMembership, pm.membership_id)
        if membership:
            result.append(
                ProjectMemberOut(
                    membership_id=membership.id,
                    user_id=membership.user_id,
                    full_name=membership.user.full_name,
                    email=membership.user.email,
                    role=membership.role.value,
                )
            )
    return result


@router.post("/projects/{project_id}/members", response_model=ProjectMemberOut)
def add_project_member(
    project_id: str,
    body: AddProjectMemberRequest,
    ctx: AuthContext = Depends(require_agency),
    db: Session = Depends(get_db),
):
    if not ctx.is_agency_admin:
        raise HTTPException(status_code=403, detail="Admin only")
    project = get_project_for_context(db, ctx, project_id)
    membership = (
        db.query(AgencyMembership)
        .filter(AgencyMembership.id == body.membership_id, AgencyMembership.agency_id == ctx.agency_id)
        .first()
    )
    if not membership:
        raise HTTPException(status_code=404, detail="Membership not found")
    existing = (
        db.query(ProjectMember)
        .filter(ProjectMember.project_id == project.id, ProjectMember.membership_id == membership.id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="Already assigned")
    db.add(ProjectMember(project_id=project.id, membership_id=membership.id))
    db.commit()
    return ProjectMemberOut(
        membership_id=membership.id,
        user_id=membership.user_id,
        full_name=membership.user.full_name,
        email=membership.user.email,
        role=membership.role.value,
    )


@router.delete("/projects/{project_id}/members/{membership_id}")
def delete_project_member(
    project_id: str,
    membership_id: str,
    ctx: AuthContext = Depends(require_agency),
    db: Session = Depends(get_db),
):
    if not ctx.is_agency_admin:
        raise HTTPException(status_code=403, detail="Admin only")
    get_project_for_context(db, ctx, project_id)
    remove_project_member(db, project_id, membership_id)
    return {"ok": True, "message": "Member removed; their task assignments in this project were cleared"}
