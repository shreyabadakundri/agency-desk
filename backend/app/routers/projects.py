from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import AuthContext, get_current_context, get_project_for_context, require_agency
from app.models import Client, Project, ProjectMember
from app.schemas import ClientOut, ProjectCreate, ProjectOut

router = APIRouter(tags=["projects"])


def _project_out(project: Project, db: Session) -> ProjectOut:
    client = db.get(Client, project.client_id)
    return ProjectOut(
        id=project.id,
        name=project.name,
        description=project.description,
        client_id=project.client_id,
        client_name=client.name if client else None,
        agency_id=project.agency_id,
    )


@router.get("/clients", response_model=list[ClientOut])
def list_clients(ctx: AuthContext = Depends(require_agency), db: Session = Depends(get_db)):
    return db.query(Client).filter(Client.agency_id == ctx.agency_id).all()


@router.get("/projects", response_model=list[ProjectOut])
def list_projects(ctx: AuthContext = Depends(get_current_context), db: Session = Depends(get_db)):
    query = db.query(Project).filter(Project.agency_id == ctx.agency_id)
    if ctx.is_client:
        query = query.filter(Project.client_id == ctx.client_id)
    elif ctx.is_agency_member:
        query = query.join(ProjectMember).filter(ProjectMember.membership_id == ctx.membership_id)
    return [_project_out(p, db) for p in query.all()]


@router.post("/projects", response_model=ProjectOut)
def create_project(
    body: ProjectCreate,
    ctx: AuthContext = Depends(require_agency),
    db: Session = Depends(get_db),
):
    client = db.get(Client, body.client_id)
    if not client or client.agency_id != ctx.agency_id:
        raise HTTPException(status_code=404, detail="Client not found")
    project = Project(
        client_id=body.client_id,
        agency_id=ctx.agency_id,
        name=body.name,
        description=body.description,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return _project_out(project, db)


@router.get("/projects/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: str,
    ctx: AuthContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    return _project_out(get_project_for_context(db, ctx, project_id), db)
