from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import AuthContext, require_agency
from app.models import AgencyMembership
from app.schemas import ProjectMemberOut

router = APIRouter(tags=["team"])


@router.get("/memberships", response_model=list[ProjectMemberOut])
def list_agency_members(ctx: AuthContext = Depends(require_agency), db: Session = Depends(get_db)):
    memberships = (
        db.query(AgencyMembership)
        .filter(AgencyMembership.agency_id == ctx.agency_id)
        .all()
    )
    return [
        ProjectMemberOut(
            membership_id=m.id,
            user_id=m.user_id,
            full_name=m.user.full_name,
            email=m.user.email,
            role=m.role.value,
        )
        for m in memberships
    ]
