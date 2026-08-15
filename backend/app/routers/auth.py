from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import create_access_token, hash_password, verify_password
from app.database import get_db
from app.models import Agency, AgencyMembership, Client, ClientInvite, ClientPortalAccess, InviteStatus, User
from app.schemas import (
    AcceptInviteRequest,
    ContextOption,
    LoginRequest,
    LoginResponse,
    SessionRequest,
    TokenResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _build_contexts(db: Session, user: User) -> list[ContextOption]:
    contexts: list[ContextOption] = []
    for membership in user.memberships:
        agency = db.get(Agency, membership.agency_id)
        contexts.append(
            ContextOption(
                context_type="agency",
                agency_id=membership.agency_id,
                agency_name=agency.name if agency else "Unknown",
                role=membership.role.value,
                membership_id=membership.id,
            )
        )
    for access in user.client_access:
        client = db.get(Client, access.client_id)
        if not client:
            continue
        agency = db.get(Agency, client.agency_id)
        contexts.append(
            ContextOption(
                context_type="client",
                agency_id=client.agency_id,
                agency_name=agency.name if agency else "Unknown",
                role="client_user",
                client_id=client.id,
                client_name=client.name,
            )
        )
    return contexts


@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.lower()).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return LoginResponse(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        contexts=_build_contexts(db, user),
    )


@router.post("/session", response_model=TokenResponse)
def create_session(body: SessionRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.lower()).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if body.context_type == "agency":
        membership = (
            db.query(AgencyMembership)
            .filter(
                AgencyMembership.user_id == user.id,
                AgencyMembership.agency_id == body.agency_id,
                AgencyMembership.id == body.membership_id,
            )
            .first()
        )
        if not membership:
            raise HTTPException(status_code=403, detail="Invalid agency context")
        token = create_access_token(
            {
                "sub": user.id,
                "context_type": "agency",
                "agency_id": body.agency_id,
                "membership_id": membership.id,
                "role": membership.role.value,
            }
        )
        return TokenResponse(
            access_token=token,
            role=membership.role.value,
            agency_id=body.agency_id,
            context_type="agency",
        )

    access = (
        db.query(ClientPortalAccess)
        .filter(
            ClientPortalAccess.user_id == user.id,
            ClientPortalAccess.client_id == body.client_id,
        )
        .first()
    )
    if not access:
        raise HTTPException(status_code=403, detail="Invalid client context")
    client = db.get(Client, body.client_id)
    if not client or client.agency_id != body.agency_id:
        raise HTTPException(status_code=403, detail="Invalid client context")
    token = create_access_token(
        {
            "sub": user.id,
            "context_type": "client",
            "agency_id": body.agency_id,
            "client_id": body.client_id,
            "role": "client_user",
        }
    )
    return TokenResponse(
        access_token=token,
        role="client_user",
        agency_id=body.agency_id,
        context_type="client",
    )


@router.post("/accept-invite", response_model=LoginResponse)
def accept_invite(body: AcceptInviteRequest, db: Session = Depends(get_db)):
    invite = db.query(ClientInvite).filter(ClientInvite.token == body.token).first()
    if not invite:
        raise HTTPException(status_code=404, detail="Invite not found")

    if invite.status == InviteStatus.accepted:
        user = db.query(User).filter(User.email == invite.email).first()
        if not user:
            raise HTTPException(status_code=400, detail="Invite already used but user missing")
        return LoginResponse(
            user_id=user.id,
            email=user.email,
            full_name=user.full_name,
            contexts=_build_contexts(db, user),
        )

    if invite.status != InviteStatus.pending:
        raise HTTPException(status_code=400, detail="Invite is no longer valid")

    user = db.query(User).filter(User.email == invite.email.lower()).first()
    if not user:
        user = User(
            email=invite.email.lower(),
            password_hash=hash_password(body.password),
            full_name=body.full_name,
        )
        db.add(user)
        db.flush()
    else:
        if not verify_password(body.password, user.password_hash):
            raise HTTPException(status_code=400, detail="Account exists — use your existing password")

    existing_access = (
        db.query(ClientPortalAccess)
        .filter(ClientPortalAccess.user_id == user.id, ClientPortalAccess.client_id == invite.client_id)
        .first()
    )
    if not existing_access:
        db.add(ClientPortalAccess(user_id=user.id, client_id=invite.client_id))

    invite.status = InviteStatus.accepted
    from datetime import datetime, timezone

    invite.accepted_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    return LoginResponse(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        contexts=_build_contexts(db, user),
    )
