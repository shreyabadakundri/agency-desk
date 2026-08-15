"""Seed AgencyDesk with realistic demo data."""

import argparse
import sys
from datetime import date, timedelta

from app.auth import hash_password
from app.database import Base, SessionLocal, engine
from app.models import (
    Agency,
    AgencyMembership,
    AgencyRole,
    Client,
    ClientInvite,
    ClientPortalAccess,
    Comment,
    FileAttachment,
    FileApprovalStatus,
    InviteStatus,
    Project,
    ProjectMember,
    Task,
    TaskPriority,
    TaskStatus,
    TimeEntry,
    User,
)
from app.services import generate_invite_token, save_upload_file

Base.metadata.create_all(bind=engine)


def reset_db(db):
    for table in reversed(Base.metadata.sorted_tables):
        db.execute(table.delete())
    db.commit()


def seed(force: bool = False):
    db = SessionLocal()
    try:
        if db.query(Agency).first():
            if not force:
                print("Database already seeded. Run with --reset to replace demo data.")
                return
            reset_db(db)
            print("Resetting demo data…")

        today = date.today()

        agency_a = Agency(name="Pixel Studio")
        agency_b = Agency(name="Northwind Creative")
        db.add_all([agency_a, agency_b])
        db.flush()

        admin_a = User(
            email="admin@pixelstudio.test",
            password_hash=hash_password("password123"),
            full_name="Alex Rivera",
        )
        member_a = User(
            email="member@pixelstudio.test",
            password_hash=hash_password("password123"),
            full_name="Morgan Chen",
        )
        admin_b = User(
            email="admin@northwind.test",
            password_hash=hash_password("password123"),
            full_name="Blake Morrison",
        )
        client_user = User(
            email="client@example.com",
            password_hash=hash_password("password123"),
            full_name="Jordan Walsh",
        )
        db.add_all([admin_a, member_a, admin_b, client_user])
        db.flush()

        mem_admin_a = AgencyMembership(user_id=admin_a.id, agency_id=agency_a.id, role=AgencyRole.agency_admin)
        mem_member_a = AgencyMembership(user_id=member_a.id, agency_id=agency_a.id, role=AgencyRole.agency_member)
        mem_admin_b = AgencyMembership(user_id=admin_b.id, agency_id=agency_b.id, role=AgencyRole.agency_admin)
        db.add_all([mem_admin_a, mem_member_a, mem_admin_b])
        db.flush()

        client_a = Client(agency_id=agency_a.id, name="Acme Corp")
        client_b = Client(agency_id=agency_b.id, name="Globex Inc")
        db.add_all([client_a, client_b])
        db.flush()

        db.add_all(
            [
                ClientPortalAccess(user_id=client_user.id, client_id=client_a.id),
                ClientPortalAccess(user_id=client_user.id, client_id=client_b.id),
            ]
        )

        project_a = Project(
            agency_id=agency_a.id,
            client_id=client_a.id,
            name="Website Redesign 2026",
            description="Full marketing site refresh — new IA, design system, and Webflow build for the Q4 launch.",
        )
        project_b = Project(
            agency_id=agency_b.id,
            client_id=client_b.id,
            name="Brand Identity Refresh",
            description="Updated logo suite, color palette, typography, and brand guidelines for global rollout.",
        )
        db.add_all([project_a, project_b])
        db.flush()

        db.add(ProjectMember(project_id=project_a.id, membership_id=mem_member_a.id))

        tasks_a = [
            Task(
                project_id=project_a.id,
                agency_id=agency_a.id,
                title="Homepage hero & navigation mockups",
                description="Desktop and mobile variants for stakeholder review.",
                status=TaskStatus.in_progress,
                priority=TaskPriority.high,
                assignee_membership_id=mem_member_a.id,
                assignee_name="Morgan Chen",
                assignee_designation="UI Designer",
                due_date=today + timedelta(days=5),
                is_internal=False,
            ),
            Task(
                project_id=project_a.id,
                agency_id=agency_a.id,
                title="Internal QA — accessibility audit",
                description="Run axe checks before sharing with client.",
                status=TaskStatus.todo,
                priority=TaskPriority.medium,
                assignee_membership_id=mem_member_a.id,
                assignee_name="Morgan Chen",
                assignee_designation="UI Designer",
                due_date=today + timedelta(days=12),
                is_internal=True,
            ),
            Task(
                project_id=project_a.id,
                agency_id=agency_a.id,
                title="Pricing page copy review",
                status=TaskStatus.review,
                priority=TaskPriority.medium,
                due_date=today + timedelta(days=2),
                is_internal=False,
            ),
            Task(
                project_id=project_a.id,
                agency_id=agency_a.id,
                title="Analytics & conversion tracking setup",
                status=TaskStatus.todo,
                priority=TaskPriority.low,
                due_date=today + timedelta(days=18),
                is_internal=True,
            ),
            Task(
                project_id=project_a.id,
                agency_id=agency_a.id,
                title="Launch checklist & handoff docs",
                status=TaskStatus.done,
                priority=TaskPriority.high,
                due_date=today - timedelta(days=3),
                is_internal=False,
            ),
        ]
        tasks_b = [
            Task(
                project_id=project_b.id,
                agency_id=agency_b.id,
                title="Logo exploration — round 2",
                status=TaskStatus.in_progress,
                priority=TaskPriority.high,
                due_date=today + timedelta(days=7),
                is_internal=False,
            ),
            Task(
                project_id=project_b.id,
                agency_id=agency_b.id,
                title="Competitive audit deck",
                status=TaskStatus.review,
                priority=TaskPriority.medium,
                due_date=today + timedelta(days=4),
                is_internal=False,
            ),
        ]
        db.add_all(tasks_a + tasks_b)
        db.flush()

        db.add_all(
            [
                Comment(
                    task_id=tasks_a[0].id,
                    agency_id=agency_a.id,
                    author_user_id=admin_a.id,
                    body="Strong direction — let's tighten the CTA contrast before we share externally.",
                    is_internal=True,
                ),
                Comment(
                    task_id=tasks_a[0].id,
                    agency_id=agency_a.id,
                    author_user_id=client_user.id,
                    body="Love the layout. Could we try a darker hero background with the product screenshot?",
                    is_internal=False,
                ),
                Comment(
                    task_id=tasks_a[2].id,
                    agency_id=agency_a.id,
                    author_user_id=client_user.id,
                    body="Pricing tiers look good. Can we clarify what's included in Enterprise?",
                    is_internal=False,
                ),
                TimeEntry(
                    task_id=tasks_a[0].id,
                    agency_id=agency_a.id,
                    user_id=member_a.id,
                    duration_hours=4.0,
                    note="Wireframes & first-pass visual design",
                    entry_date=today - timedelta(days=2),
                ),
                TimeEntry(
                    task_id=tasks_a[0].id,
                    agency_id=agency_a.id,
                    user_id=member_a.id,
                    duration_hours=2.5,
                    note="Client feedback revisions",
                    entry_date=today - timedelta(days=1),
                ),
                TimeEntry(
                    task_id=tasks_a[4].id,
                    agency_id=agency_a.id,
                    user_id=member_a.id,
                    duration_hours=1.5,
                    note="Final launch documentation",
                    entry_date=today - timedelta(days=4),
                ),
                FileAttachment(
                    task_id=tasks_a[0].id,
                    agency_id=agency_a.id,
                    uploaded_by_user_id=member_a.id,
                    filename="Acme_Homepage_v3.pdf",
                    stored_name=save_upload_file(b"%PDF-1.4 demo homepage", "Acme_Homepage_v3.pdf"),
                    is_internal=False,
                    approval_status=FileApprovalStatus.pending,
                ),
                FileAttachment(
                    task_id=tasks_a[0].id,
                    agency_id=agency_a.id,
                    uploaded_by_user_id=member_a.id,
                    filename="Mobile_Nav_Exploration.fig",
                    stored_name=save_upload_file(b"FIG demo file", "Mobile_Nav_Exploration.fig"),
                    is_internal=False,
                    approval_status=FileApprovalStatus.approved,
                ),
                FileAttachment(
                    task_id=tasks_a[1].id,
                    agency_id=agency_a.id,
                    uploaded_by_user_id=admin_a.id,
                    filename="QA_Checklist_Internal.xlsx",
                    stored_name=save_upload_file(b"XLSX demo internal", "QA_Checklist_Internal.xlsx"),
                    is_internal=True,
                ),
            ]
        )

        invite = ClientInvite(
            client_id=client_a.id,
            email="sarah.marketing@acme.com",
            token=generate_invite_token(),
            status=InviteStatus.pending,
        )
        db.add(invite)
        db.commit()

        print("Seed complete.")
        print("\nDemo accounts (password: password123):")
        print("  admin@pixelstudio.test   — Pixel Studio admin")
        print("  member@pixelstudio.test  — Pixel Studio member")
        print("  admin@northwind.test     — Northwind admin")
        print("  client@example.com       — Client portal (Acme Corp + Globex Inc)")
        print(f"\nPending invite token: {invite.token}")
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="Replace existing demo data")
    args = parser.parse_args()
    seed(force=args.reset)
