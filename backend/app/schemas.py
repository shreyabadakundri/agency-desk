from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.models import FileApprovalStatus, InviteStatus, TaskPriority, TaskStatus


class LoginRequest(BaseModel):
    email: str
    password: str


class ContextOption(BaseModel):
    context_type: Literal["agency", "client"]
    agency_id: str
    agency_name: str
    role: str
    membership_id: str | None = None
    client_id: str | None = None
    client_name: str | None = None


class LoginResponse(BaseModel):
    user_id: str
    email: str
    full_name: str
    contexts: list[ContextOption]


class SelectContextRequest(BaseModel):
    context_type: Literal["agency", "client"]
    agency_id: str
    membership_id: str | None = None
    client_id: str | None = None


class SessionRequest(SelectContextRequest):
    email: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    agency_id: str
    context_type: Literal["agency", "client"]


class ClientOut(BaseModel):
    id: str
    name: str
    agency_id: str

    model_config = {"from_attributes": True}


class ProjectOut(BaseModel):
    id: str
    name: str
    description: str | None
    client_id: str
    client_name: str | None = None
    agency_id: str

    model_config = {"from_attributes": True}


class ProjectCreate(BaseModel):
    client_id: str
    name: str
    description: str | None = None


class TaskOut(BaseModel):
    id: str
    project_id: str
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    assignee_membership_id: str | None
    assignee_name: str | None = None
    assignee_designation: str | None = None
    due_date: date | None
    is_internal: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TaskCreate(BaseModel):
    title: str
    description: str | None = None
    status: TaskStatus = TaskStatus.todo
    priority: TaskPriority = TaskPriority.medium
    assignee_membership_id: str | None = None
    assignee_name: str | None = None
    assignee_designation: str | None = None
    due_date: date | None = None
    is_internal: bool = False


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    assignee_membership_id: str | None = None
    assignee_name: str | None = None
    assignee_designation: str | None = None
    due_date: date | None = None
    is_internal: bool | None = None


class CommentOut(BaseModel):
    id: str
    task_id: str
    body: str
    is_internal: bool
    author_user_id: str
    author_name: str
    created_at: datetime


class CommentCreate(BaseModel):
    body: str = Field(min_length=1)
    is_internal: bool = False


class TimeEntryOut(BaseModel):
    id: str
    task_id: str
    duration_hours: float
    note: str | None
    entry_date: date
    user_id: str
    user_name: str

    model_config = {"from_attributes": True}


class TimeEntryCreate(BaseModel):
    duration_hours: float = Field(gt=0)
    note: str | None = None
    entry_date: date


class FileOut(BaseModel):
    id: str
    task_id: str
    filename: str
    is_internal: bool
    approval_status: FileApprovalStatus
    uploaded_by_user_id: str
    created_at: datetime

    model_config = {"from_attributes": True}


class FileApprovalUpdate(BaseModel):
    approval_status: Literal["approved", "needs_changes"]


class DashboardOut(BaseModel):
    task_counts_by_status: dict[str, int]
    total_hours_logged: float
    visible_task_count: int


class OverviewOut(BaseModel):
    project_count: int
    task_count: int
    task_counts_by_status: dict[str, int]
    total_hours_logged: float
    pending_file_approvals: int
    projects: list[dict]


class InviteCreate(BaseModel):
    email: str


class InviteOut(BaseModel):
    id: str
    email: str
    status: InviteStatus
    token: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AcceptInviteRequest(BaseModel):
    token: str
    password: str
    full_name: str


class ProjectMemberOut(BaseModel):
    membership_id: str
    user_id: str
    full_name: str
    email: str
    role: str


class AddProjectMemberRequest(BaseModel):
    membership_id: str
