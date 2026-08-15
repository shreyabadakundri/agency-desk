import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import hash_password
from app.database import Base, get_db
from app.main import app
from app.models import (
    Agency,
    AgencyMembership,
    AgencyRole,
    Client,
    ClientInvite,
    ClientPortalAccess,
    Comment,
    FileAttachment,
    InviteStatus,
    Project,
    ProjectMember,
    Task,
    TaskStatus,
    User,
)
from app.services import upsert_client_invite

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture()
def db():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _seed_isolation_fixtures(db):
    agency_a = Agency(name="Agency A")
    agency_b = Agency(name="Agency B")
    db.add_all([agency_a, agency_b])
    db.flush()

    admin_a = User(email="a@test.com", password_hash=hash_password("pass"), full_name="Admin A")
    admin_b = User(email="b@test.com", password_hash=hash_password("pass"), full_name="Admin B")
    client_user = User(email="shared@test.com", password_hash=hash_password("pass"), full_name="Shared Client")
    db.add_all([admin_a, admin_b, client_user])
    db.flush()

    mem_a = AgencyMembership(user_id=admin_a.id, agency_id=agency_a.id, role=AgencyRole.agency_admin)
    mem_b = AgencyMembership(user_id=admin_b.id, agency_id=agency_b.id, role=AgencyRole.agency_admin)
    db.add_all([mem_a, mem_b])
    db.flush()

    client_a = Client(agency_id=agency_a.id, name="Client A")
    client_b = Client(agency_id=agency_b.id, name="Client B")
    db.add_all([client_a, client_b])
    db.flush()

    db.add_all(
        [
            ClientPortalAccess(user_id=client_user.id, client_id=client_a.id),
            ClientPortalAccess(user_id=client_user.id, client_id=client_b.id),
        ]
    )

    project_a = Project(agency_id=agency_a.id, client_id=client_a.id, name="Project A")
    project_b = Project(agency_id=agency_b.id, client_id=client_b.id, name="Project B")
    db.add_all([project_a, project_b])
    db.flush()

    public_task = Task(
        project_id=project_a.id,
        agency_id=agency_a.id,
        title="Public task",
        is_internal=False,
        status=TaskStatus.todo,
    )
    internal_task = Task(
        project_id=project_a.id,
        agency_id=agency_a.id,
        title="Secret internal task",
        is_internal=True,
        status=TaskStatus.todo,
    )
    task_b = Task(
        project_id=project_b.id,
        agency_id=agency_b.id,
        title="Agency B task",
        is_internal=False,
        status=TaskStatus.todo,
    )
    db.add_all([public_task, internal_task, task_b])
    db.flush()

    db.add_all(
        [
            Comment(
                task_id=public_task.id,
                agency_id=agency_a.id,
                author_user_id=admin_a.id,
                body="Public comment",
                is_internal=False,
            ),
            Comment(
                task_id=public_task.id,
                agency_id=agency_a.id,
                author_user_id=admin_a.id,
                body="Internal note",
                is_internal=True,
            ),
            FileAttachment(
                task_id=public_task.id,
                agency_id=agency_a.id,
                uploaded_by_user_id=admin_a.id,
                filename="public.pdf",
                stored_name="public.pdf",
                is_internal=False,
            ),
            FileAttachment(
                task_id=public_task.id,
                agency_id=agency_a.id,
                uploaded_by_user_id=admin_a.id,
                filename="secret.docx",
                stored_name="secret.docx",
                is_internal=True,
            ),
        ]
    )
    db.commit()

    return {
        "agency_a": agency_a,
        "agency_b": agency_b,
        "mem_a": mem_a,
        "mem_b": mem_b,
        "client_a": client_a,
        "client_b": client_b,
        "client_user": client_user,
        "project_a": project_a,
        "project_b": project_b,
        "public_task": public_task,
        "internal_task": internal_task,
        "task_b": task_b,
    }


def _session(client, email, context_type, agency_id, **kwargs):
    body = {"email": email, "context_type": context_type, "agency_id": agency_id, **kwargs}
    res = client.post("/api/auth/session", json=body)
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_cross_tenant_project_access_blocked(client, db):
    data = _seed_isolation_fixtures(db)
    token_a = _session(
        client, "a@test.com", "agency", data["agency_a"].id, membership_id=data["mem_a"].id
    )
    res = client.get(
        f"/api/projects/{data['project_b'].id}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res.status_code == 404


def test_cross_tenant_task_access_blocked(client, db):
    data = _seed_isolation_fixtures(db)
    token_a = _session(
        client, "a@test.com", "agency", data["agency_a"].id, membership_id=data["mem_a"].id
    )
    res = client.get(
        f"/api/tasks/{data['task_b'].id}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res.status_code == 404


def test_client_cannot_see_internal_tasks(client, db):
    data = _seed_isolation_fixtures(db)
    token = _session(
        client,
        "shared@test.com",
        "client",
        data["agency_a"].id,
        client_id=data["client_a"].id,
    )
    res = client.get(
        f"/api/projects/{data['project_a'].id}/tasks",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    titles = {t["title"] for t in res.json()}
    assert "Public task" in titles
    assert "Secret internal task" not in titles


def test_client_search_cannot_find_internal_tasks(client, db):
    data = _seed_isolation_fixtures(db)
    token = _session(
        client,
        "shared@test.com",
        "client",
        data["agency_a"].id,
        client_id=data["client_a"].id,
    )
    res = client.get(
        f"/api/projects/{data['project_a'].id}/tasks",
        params={"search": "Secret"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    assert res.json() == []


def test_client_cannot_fetch_internal_task_by_id(client, db):
    data = _seed_isolation_fixtures(db)
    token = _session(
        client,
        "shared@test.com",
        "client",
        data["agency_a"].id,
        client_id=data["client_a"].id,
    )
    res = client.get(
        f"/api/tasks/{data['internal_task'].id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 404


def test_client_comments_hide_internal(client, db):
    data = _seed_isolation_fixtures(db)
    token = _session(
        client,
        "shared@test.com",
        "client",
        data["agency_a"].id,
        client_id=data["client_a"].id,
    )
    res = client.get(
        f"/api/tasks/{data['public_task'].id}/comments",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    bodies = {c["body"] for c in res.json()}
    assert "Public comment" in bodies
    assert "Internal note" not in bodies


def test_client_cannot_see_internal_files(client, db):
    data = _seed_isolation_fixtures(db)
    token = _session(
        client,
        "shared@test.com",
        "client",
        data["agency_a"].id,
        client_id=data["client_a"].id,
    )
    res = client.get(
        f"/api/tasks/{data['public_task'].id}/files",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    names = {f["filename"] for f in res.json()}
    assert "public.pdf" in names
    assert "secret.docx" not in names


def test_client_dashboard_excludes_internal_tasks(client, db):
    data = _seed_isolation_fixtures(db)
    token = _session(
        client,
        "shared@test.com",
        "client",
        data["agency_a"].id,
        client_id=data["client_a"].id,
    )
    res = client.get(
        f"/api/projects/{data['project_a'].id}/dashboard",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    assert res.json()["visible_task_count"] == 1


def test_client_cannot_change_task_status(client, db):
    data = _seed_isolation_fixtures(db)
    token = _session(
        client,
        "shared@test.com",
        "client",
        data["agency_a"].id,
        client_id=data["client_a"].id,
    )
    res = client.patch(
        f"/api/tasks/{data['public_task'].id}",
        json={"status": "done"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 403


def test_client_cannot_create_tasks(client, db):
    data = _seed_isolation_fixtures(db)
    token = _session(
        client,
        "shared@test.com",
        "client",
        data["agency_a"].id,
        client_id=data["client_a"].id,
    )
    res = client.post(
        f"/api/projects/{data['project_a'].id}/tasks",
        json={"title": "Client created", "status": "todo", "priority": "medium"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 403


def test_one_user_two_agency_contexts(client, db):
    data = _seed_isolation_fixtures(db)
    login = client.post("/api/auth/login", json={"email": "shared@test.com", "password": "pass"})
    assert login.status_code == 200
    contexts = login.json()["contexts"]
    assert len(contexts) == 2
    agency_ids = {c["agency_id"] for c in contexts}
    assert data["agency_a"].id in agency_ids
    assert data["agency_b"].id in agency_ids


def test_client_session_scoped_to_one_agency(client, db):
    data = _seed_isolation_fixtures(db)
    token_a = _session(
        client,
        "shared@test.com",
        "client",
        data["agency_a"].id,
        client_id=data["client_a"].id,
    )
    res = client.get(
        f"/api/projects/{data['project_b'].id}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res.status_code == 404


def test_resend_invite_does_not_duplicate(client, db):
    data = _seed_isolation_fixtures(db)
    first = upsert_client_invite(db, data["client_a"].id, "invitee@test.com")
    second = upsert_client_invite(db, data["client_a"].id, "invitee@test.com")
    assert first.id == second.id
    pending = (
        db.query(ClientInvite)
        .filter(
            ClientInvite.client_id == data["client_a"].id,
            ClientInvite.email == "invitee@test.com",
            ClientInvite.status == InviteStatus.pending,
        )
        .all()
    )
    assert len(pending) == 1


def test_accept_invite_twice_is_idempotent(client, db):
    data = _seed_isolation_fixtures(db)
    invite = upsert_client_invite(db, data["client_a"].id, "newclient@test.com")
    payload = {"token": invite.token, "password": "pass123", "full_name": "New Client"}
    first = client.post("/api/auth/accept-invite", json=payload)
    assert first.status_code == 200
    second = client.post("/api/auth/accept-invite", json=payload)
    assert second.status_code == 200
    access_rows = (
        db.query(ClientPortalAccess)
        .join(User, User.id == ClientPortalAccess.user_id)
        .filter(User.email == "newclient@test.com", ClientPortalAccess.client_id == data["client_a"].id)
        .count()
    )
    assert access_rows == 1


def test_removing_member_clears_assignments(client, db):
    data = _seed_isolation_fixtures(db)
    member = User(email="mem@test.com", password_hash=hash_password("pass"), full_name="Member")
    db.add(member)
    db.flush()
    mem = AgencyMembership(user_id=member.id, agency_id=data["agency_a"].id, role=AgencyRole.agency_member)
    db.add(mem)
    db.flush()
    db.add(ProjectMember(project_id=data["project_a"].id, membership_id=mem.id))
    task = Task(
        project_id=data["project_a"].id,
        agency_id=data["agency_a"].id,
        title="Assigned",
        assignee_membership_id=mem.id,
        is_internal=False,
        status=TaskStatus.todo,
    )
    db.add(task)
    db.commit()

    token = _session(
        client, "a@test.com", "agency", data["agency_a"].id, membership_id=data["mem_a"].id
    )
    res = client.delete(
        f"/api/projects/{data['project_a'].id}/members/{mem.id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    db.refresh(task)
    assert task.assignee_membership_id is None
