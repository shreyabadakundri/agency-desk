import { useEffect, useState } from "react";
import { Link, Navigate, Route, Routes, useNavigate, useParams } from "react-router-dom";
import {
  api,
  Comment,
  ContextOption,
  Dashboard,
  FileAttachment,
  LoginResponse,
  Project,
  Task,
  TimeEntry,
  ProjectMember,
} from "./api";
import { KanbanBoard } from "./KanbanBoard";
import { AppLayout } from "./Layout";
import { useAuth } from "./hooks";
import { HomePage } from "./pages/HomePage";
import { ClientsPage } from "./pages/ClientsPage";
import { useToast } from "./Toast";
import {
  approvalLabel,
  formatDateTime,
  formatPriority,
  formatRelativeDue,
  formatRole,
  formatStatus,
  getInitials,
  STATUS_ORDER,
  STATUS_THEME,
} from "./utils";

function LoginPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("admin@pixelstudio.test");
  const [password, setPassword] = useState("password123");
  const [loginData, setLoginData] = useState<LoginResponse | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function pickContext(data: LoginResponse, ctx: ContextOption) {
    const session = await api.session(data.email, ctx);
    localStorage.setItem("token", session.access_token);
    localStorage.setItem("role", session.role);
    localStorage.setItem("email", data.email);
    localStorage.setItem("fullName", data.full_name);
    localStorage.setItem("agencyName", ctx.client_name ? `${ctx.agency_name} · ${ctx.client_name}` : ctx.agency_name);
    navigate("/");
  }

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const data = await api.login(email, password);
      if (data.contexts.length === 1) {
        await pickContext(data, data.contexts[0]);
      } else {
        setLoginData(data);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setLoading(false);
    }
  }

  if (loginData) {
    return (
      <div className="auth-page">
        <div className="auth-hero">
          <h1>Choose your workspace</h1>
          <p>You have access to multiple agencies or client accounts. Select where you want to work today.</p>
        </div>
        <div className="auth-panel">
          <div className="auth-card">
            <h2>Welcome back, {loginData.full_name.split(" ")[0]}</h2>
            <p className="subtitle">Pick a workspace to continue</p>
            <div className="context-grid">
              {loginData.contexts.map((ctx) => (
                <button
                  key={`${ctx.context_type}-${ctx.agency_id}-${ctx.client_id || ctx.membership_id}`}
                  className="context-card"
                  onClick={() => pickContext(loginData, ctx)}
                >
                  <strong>{ctx.client_name || ctx.agency_name}</strong>
                  <span>
                    {ctx.client_name ? ctx.agency_name : "Agency workspace"} · {formatRole(ctx.role)}
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="auth-page">
      <div className="auth-hero">
        <h1>Client work, clearly managed</h1>
        <p>
          AgencyDesk helps creative agencies run projects, share deliverables with clients, and keep internal work
          private — all in one place.
        </p>
        <div className="auth-features">
          <div className="auth-feature">
            <span className="auth-feature-dot" /> Kanban boards with client-visible tasks
          </div>
          <div className="auth-feature">
            <span className="auth-feature-dot" /> Time tracking & file approvals
          </div>
          <div className="auth-feature">
            <span className="auth-feature-dot" /> Secure multi-tenant workspaces
          </div>
        </div>
      </div>
      <div className="auth-panel">
        <div className="auth-card">
          <h2>Sign in</h2>
          <p className="subtitle">Enter your credentials to access your workspace</p>
          <form className="auth-form" onSubmit={handleLogin}>
            <div>
              <label htmlFor="email">Work email</label>
              <input id="email" value={email} onChange={(e) => setEmail(e.target.value)} type="email" required />
            </div>
            <div>
              <label htmlFor="password">Password</label>
              <input
                id="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                type="password"
                required
              />
            </div>
            {error && <p className="error">{error}</p>}
            <button className="btn btn-primary" type="submit" disabled={loading} style={{ width: "100%" }}>
              {loading ? "Signing in…" : "Continue"}
            </button>
          </form>
          <div className="demo-hint">
            <p className="muted" style={{ marginBottom: "0.5rem" }}>Quick demo login (password: password123)</p>
            <div className="demo-buttons">
              {[
                ["admin@pixelstudio.test", "Agency Admin"],
                ["member@pixelstudio.test", "Team Member"],
                ["client@example.com", "Client Portal"],
              ].map(([em, label]) => (
                <button
                  key={em}
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => {
                    setEmail(em);
                    setPassword("password123");
                  }}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function ProjectsPage() {
  const { isClient } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [progress, setProgress] = useState<Record<string, number>>({});
  const [error, setError] = useState("");

  useEffect(() => {
    api.projects()
      .then(async (list) => {
        setProjects(list);
        const stats = await Promise.all(list.map((p) => api.dashboard(p.id)));
        const map: Record<string, number> = {};
        list.forEach((p, i) => {
          const d = stats[i];
          const total = d.visible_task_count || 0;
          const done = d.task_counts_by_status.done || 0;
          map[p.id] = total ? Math.round((done / total) * 100) : 0;
        });
        setProgress(map);
      })
      .catch((e) => setError(e.message));
  }, []);

  return (
    <AppLayout>
      <div className="page-header">
        <div>
          <h1>{isClient ? "Your projects" : "Active projects"}</h1>
          <p>
            {isClient
              ? "Track progress, review deliverables, and leave feedback on shared work."
              : "Manage client engagements, tasks, and deliverables across your portfolio."}
          </p>
        </div>
      </div>
      {error && <p className="error">{error}</p>}
      {!projects.length && !error ? (
        <div className="card empty-state">No projects are visible for your account yet.</div>
      ) : (
        <div className="project-grid">
          {projects.map((p) => (
            <Link key={p.id} to={`/projects/${p.id}`} className="card project-card">
              <h3>{p.name}</h3>
              <p>{p.description || "No description provided."}</p>
              <div className="project-progress">
                <div className="progress-bar sm">
                  <div className="progress-fill" style={{ width: `${progress[p.id] || 0}%` }} />
                </div>
                <span className="muted">{progress[p.id] || 0}% complete</span>
              </div>
              <div className="project-meta">
                {p.client_name && <span className="badge client">{p.client_name}</span>}
                <span className="badge">Open board →</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </AppLayout>
  );
}

function TaskDetail({
  task,
  isAgency,
  isClient,
  onUpdated,
  onClose,
}: {
  task: Task;
  isAgency: boolean;
  isClient: boolean;
  onUpdated: () => void;
  onClose: () => void;
}) {
  const { toast } = useToast();
  const [comments, setComments] = useState<Comment[]>([]);
  const [entries, setEntries] = useState<TimeEntry[]>([]);
  const [files, setFiles] = useState<FileAttachment[]>([]);
  const [commentText, setCommentText] = useState("");
  const [internalComment, setInternalComment] = useState(false);
  const [fileInternal, setFileInternal] = useState(false);
  const [hours, setHours] = useState("1");
  const [note, setNote] = useState("");
  const [assigneeName, setAssigneeName] = useState(task.assignee_name || "");
  const [assigneeDesignation, setAssigneeDesignation] = useState(task.assignee_designation || "");

  useEffect(() => {
    setAssigneeName(task.assignee_name || "");
    setAssigneeDesignation(task.assignee_designation || "");
  }, [task.id, task.assignee_name, task.assignee_designation]);

  async function saveAssignee() {
    await api.updateTask(task.id, {
      assignee_name: assigneeName.trim() || null,
      assignee_designation: assigneeDesignation.trim() || null,
    });
    onUpdated();
    toast("Assignee updated");
  }

  const assigneeDirty =
    assigneeName.trim() !== (task.assignee_name || "") ||
    assigneeDesignation.trim() !== (task.assignee_designation || "");

  async function downloadFile(fileId: string, filename: string) {
    const res = await fetch(api.fileDownloadUrl(fileId), {
      headers: { Authorization: `Bearer ${localStorage.getItem("token") || ""}` },
    });
    if (!res.ok) throw new Error("Download failed");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  async function refresh() {
    const [c, t, f] = await Promise.all([api.comments(task.id), api.timeEntries(task.id), api.files(task.id)]);
    setComments(c);
    setEntries(t);
    setFiles(f);
  }

  useEffect(() => {
    refresh();
  }, [task.id]);

  const dueClass = task.due_date
    ? formatRelativeDue(task.due_date)?.includes("overdue")
      ? "overdue"
      : formatRelativeDue(task.due_date)?.includes("today") || formatRelativeDue(task.due_date)?.includes("tomorrow")
        ? "soon"
        : ""
    : "";

  return (
    <div className="card detail-panel">
      <div className="detail-header">
        <div>
          <div className="project-meta" style={{ marginBottom: "0.65rem" }}>
            <span className={`badge priority-${task.priority}`}>{formatPriority(task.priority)}</span>
            {task.is_internal && <span className="badge internal">Internal only</span>}
            <span className="badge">{formatStatus(task.status)}</span>
          </div>
          <h2>{task.title}</h2>
          {task.description && <p className="muted">{task.description}</p>}
          {task.due_date && <p className={`due-date ${dueClass}`}>{formatRelativeDue(task.due_date)}</p>}
          {!isAgency && (task.assignee_name || task.assignee_designation) && (
            <p className="assignee-tag">
              Assigned to: <strong>{task.assignee_name || "—"}</strong>
              {task.assignee_designation && <span className="muted"> · {task.assignee_designation}</span>}
            </p>
          )}
        </div>
        <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
          {isAgency && (
            <select
              value={task.status}
              onChange={async (e) => {
                await api.updateTask(task.id, { status: e.target.value });
                onUpdated();
              }}
            >
              {STATUS_ORDER.map((s) => (
                <option key={s} value={s}>
                  {formatStatus(s)}
                </option>
              ))}
            </select>
          )}
          <button className="btn btn-secondary" onClick={onClose}>
            Close
          </button>
        </div>
      </div>

      {isAgency && (
        <div className="assignee-box">
          <h3>Assign work to</h3>
          <p className="muted assignee-hint">Type the person&apos;s name and job title for this task.</p>
          <div className="assignee-fields">
            <div>
              <label htmlFor={`assignee-name-${task.id}`}>Name</label>
              <input
                id={`assignee-name-${task.id}`}
                type="text"
                value={assigneeName}
                onChange={(e) => setAssigneeName(e.target.value)}
                placeholder="e.g. Morgan Chen"
              />
            </div>
            <div>
              <label htmlFor={`assignee-designation-${task.id}`}>Designation</label>
              <input
                id={`assignee-designation-${task.id}`}
                type="text"
                value={assigneeDesignation}
                onChange={(e) => setAssigneeDesignation(e.target.value)}
                placeholder="e.g. UI Designer"
              />
            </div>
            <button
              className="btn btn-primary"
              type="button"
              onClick={saveAssignee}
              disabled={!assigneeDirty}
            >
              Save assignee
            </button>
          </div>
        </div>
      )}

      <div className="detail-grid">
        <div className="panel-section">
          <h3>Discussion</h3>
          <div className="comment-list">
            {comments.length === 0 && <p className="muted">No comments yet. Start the conversation.</p>}
            {comments.map((c) => (
              <div key={c.id} className="comment">
                <div className="comment-head">
                  <div className="avatar" style={{ width: 28, height: 28, fontSize: "0.7rem" }}>
                    {getInitials(c.author_name)}
                  </div>
                  <span className="comment-author">{c.author_name}</span>
                  {c.is_internal && <span className="badge internal">Internal</span>}
                  <span className="comment-time">{formatDateTime(c.created_at)}</span>
                </div>
                <p className="comment-body">{c.body}</p>
              </div>
            ))}
          </div>
          <div className="inline-form">
            <textarea
              value={commentText}
              onChange={(e) => setCommentText(e.target.value)}
              rows={3}
              placeholder={isClient ? "Share feedback with the team…" : "Add a comment…"}
            />
            {isAgency && (
              <label className="checkbox-row">
                <input type="checkbox" checked={internalComment} onChange={(e) => setInternalComment(e.target.checked)} />
                Internal note (hidden from client)
              </label>
            )}
            <button
              className="btn btn-primary"
              disabled={!commentText.trim()}
              onClick={async () => {
                await api.addComment(task.id, commentText, isAgency ? internalComment : false);
                setCommentText("");
                setInternalComment(false);
                refresh();
                toast("Comment posted");
              }}
            >
              Post comment
            </button>
          </div>
        </div>

        <div>
          <div className="panel-section">
            <h3>Time tracked</h3>
            <div className="time-list">
              {entries.length === 0 && <p className="muted">No hours logged on this task.</p>}
              {entries.map((e) => (
                <div key={e.id} className="time-item">
                  <span>
                    <strong>{e.duration_hours}h</strong> · {e.user_name}
                  </span>
                  <span className="muted">{e.entry_date}</span>
                </div>
              ))}
            </div>
            {isAgency && (
              <div className="inline-form" style={{ marginTop: "1rem" }}>
                <div className="inline-form-row">
                  <div>
                    <label>Hours</label>
                    <input value={hours} onChange={(e) => setHours(e.target.value)} type="number" step="0.25" min="0.25" />
                  </div>
                  <div>
                    <label>Note</label>
                    <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="What did you work on?" />
                  </div>
                  <button
                    className="btn btn-primary"
                    onClick={async () => {
                      await api.addTimeEntry(task.id, {
                        duration_hours: parseFloat(hours),
                        note: note || undefined,
                        entry_date: new Date().toISOString().slice(0, 10),
                      });
                      setNote("");
                      refresh();
                      onUpdated();
                    }}
                  >
                    Log
                  </button>
                </div>
              </div>
            )}
          </div>

          <div className="panel-section" style={{ marginTop: "1.5rem" }}>
            <h3>Deliverables</h3>
            <div className="file-list">
              {files.length === 0 && <p className="muted">No files attached yet.</p>}
              {files.map((f) => (
                <div key={f.id} className="file-item">
                  <div>
                    <div className="file-name">
                      <button
                        className="btn btn-ghost"
                        style={{ padding: 0, fontWeight: 600 }}
                        onClick={() => downloadFile(f.id, f.filename)}
                      >
                        {f.filename} ↓
                      </button>
                    </div>
                    <div className="project-meta" style={{ marginTop: "0.35rem" }}>
                      {f.is_internal && <span className="badge internal">Internal</span>}
                      <span
                        className={`badge ${
                          f.approval_status === "approved"
                            ? "approved"
                            : f.approval_status === "needs_changes"
                              ? "changes"
                              : "pending"
                        }`}
                      >
                        {approvalLabel(f.approval_status)}
                      </span>
                    </div>
                  </div>
                  {isClient && !f.is_internal && f.approval_status === "pending" && (
                    <div style={{ display: "flex", gap: "0.4rem" }}>
                      <button className="btn btn-success" onClick={() => api.approveFile(f.id, "approved").then(refresh)}>
                        Approve
                      </button>
                      <button className="btn btn-warning" onClick={() => api.approveFile(f.id, "needs_changes").then(refresh)}>
                        Revise
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
            {isAgency && (
              <div style={{ marginTop: "0.85rem" }}>
                <label className="checkbox-row" style={{ marginBottom: "0.5rem" }}>
                  <input type="checkbox" checked={fileInternal} onChange={(e) => setFileInternal(e.target.checked)} />
                  Internal file (hidden from client)
                </label>
                <label style={{ display: "block" }}>
                  <span className="btn btn-secondary" style={{ display: "inline-flex" }}>
                    Upload deliverable
                  </span>
                  <input
                    type="file"
                    style={{ display: "none" }}
                    onChange={async (e) => {
                      const file = e.target.files?.[0];
                      if (file) {
                        await api.uploadFile(task.id, file, fileInternal);
                        setFileInternal(false);
                        refresh();
                      }
                    }}
                  />
                </label>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function ProjectPage() {
  const { id } = useParams();
  const { isAgency, isClient, isAdmin } = useAuth();
  const { toast } = useToast();
  const [project, setProject] = useState<Project | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [members, setMembers] = useState<ProjectMember[]>([]);
  const [agencyMembers, setAgencyMembers] = useState<ProjectMember[]>([]);
  const [addMemberId, setAddMemberId] = useState("");
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [title, setTitle] = useState("");
  const [priority, setPriority] = useState("medium");
  const [dueDate, setDueDate] = useState("");
  const [assignee, setAssignee] = useState("");
  const [assigneeName, setAssigneeName] = useState("");
  const [assigneeDesignation, setAssigneeDesignation] = useState("");
  const [internal, setInternal] = useState(false);

  async function load(searchTerm = search) {
    if (!id) return;
    const [p, t, d] = await Promise.all([
      api.project(id),
      api.tasks(id, searchTerm ? { search: searchTerm } : undefined),
      api.dashboard(id),
    ]);
    setProject(p);
    setTasks(t);
    setDashboard(d);
    if (isAgency) {
      api.projectMembers(id).then(setMembers).catch(() => setMembers([]));
      if (isAdmin) api.agencyMembers().then(setAgencyMembers).catch(() => setAgencyMembers([]));
    }
  }

  useEffect(() => {
    load();
  }, [id]);

  async function moveTask(taskId: string, newStatus: string) {
    const previous = tasks;
    setTasks((prev) => prev.map((t) => (t.id === taskId ? { ...t, status: newStatus } : t)));
    try {
      await api.updateTask(taskId, { status: newStatus });
      toast(`Moved to ${formatStatus(newStatus)}`);
      load();
    } catch {
      setTasks(previous);
      toast("Could not move task — try again");
    }
  }

  const selectedTask = tasks.find((t) => t.id === selectedTaskId) || null;

  if (!project) {
    return (
      <AppLayout>
        <p className="muted">Loading project…</p>
      </AppLayout>
    );
  }

  return (
    <AppLayout>
      <div className="page-header">
        <div>
          <Link to="/projects" className="muted" style={{ fontSize: "0.875rem" }}>
            ← All projects
          </Link>
          <h1>{project.name}</h1>
          <p>{project.description}</p>
          {project.client_name && (
            <div className="project-meta" style={{ marginTop: "0.75rem" }}>
              <span className="badge client">{project.client_name}</span>
            </div>
          )}
        </div>
      </div>

      {dashboard && (
        <div className="stats-row">
          <div className="card stat-card accent">
            <div className="stat-label">Hours logged</div>
            <div className="stat-value">{dashboard.total_hours_logged.toFixed(1)}</div>
          </div>
          <div className="card stat-card">
            <div className="stat-label">{isClient ? "Your visible tasks" : "Open tasks"}</div>
            <div className="stat-value">{dashboard.visible_task_count}</div>
          </div>
          {STATUS_ORDER.map((status) => (
            <div
              className="card stat-card stat-status"
              key={status}
              style={{ borderTopColor: STATUS_THEME[status].stat }}
            >
              <div className="stat-label">{formatStatus(status)}</div>
              <div className="stat-value" style={{ color: STATUS_THEME[status].stat }}>
                {dashboard.task_counts_by_status[status] || 0}
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="card" style={{ padding: "0.85rem 1rem", marginBottom: "1rem" }}>
        <label>Search tasks</label>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by title…"
            onKeyDown={(e) => e.key === "Enter" && load(search)}
          />
          <button className="btn btn-secondary" onClick={() => load(search)}>
            Search
          </button>
          {search && (
            <button
              className="btn btn-ghost"
              onClick={() => {
                setSearch("");
                load("");
              }}
            >
              Clear
            </button>
          )}
        </div>
      </div>

      {isAgency && (
        <div className="card new-task-form">
          <div className="new-task-bar">
            <div className="field-grow">
              <label>Task title</label>
              <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Homepage hero section mockups" />
            </div>
            <div>
              <label>Priority</label>
              <select value={priority} onChange={(e) => setPriority(e.target.value)}>
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
              </select>
            </div>
            <div>
              <label>Due date</label>
              <input type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
            </div>
          </div>

          <div className="assignee-box">
            <h3>Assign work to</h3>
            <p className="muted assignee-hint">Type the name and designation of the person you are assigning this task to.</p>
            <div className="assignee-fields">
              <div>
                <label htmlFor="new-task-assignee-name">Name</label>
                <input
                  id="new-task-assignee-name"
                  type="text"
                  value={assigneeName}
                  onChange={(e) => setAssigneeName(e.target.value)}
                  placeholder="e.g. Morgan Chen"
                />
              </div>
              <div>
                <label htmlFor="new-task-assignee-designation">Designation</label>
                <input
                  id="new-task-assignee-designation"
                  type="text"
                  value={assigneeDesignation}
                  onChange={(e) => setAssigneeDesignation(e.target.value)}
                  placeholder="e.g. UI Designer"
                />
              </div>
              <div>
                <label htmlFor="new-task-team-pick">Pick from team (optional)</label>
                <select
                  id="new-task-team-pick"
                  value={assignee}
                  onChange={(e) => {
                    const id = e.target.value;
                    setAssignee(id);
                    const member = members.find((m) => m.membership_id === id);
                    if (member) {
                      setAssigneeName(member.full_name);
                      setAssigneeDesignation(formatRole(member.role));
                    }
                  }}
                >
                  <option value="">— Select to auto-fill —</option>
                  {members.map((m) => (
                    <option key={m.membership_id} value={m.membership_id}>
                      {m.full_name} ({formatRole(m.role)})
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </div>

          <div className="new-task-actions">
            <label className="checkbox-row">
              <input type="checkbox" checked={internal} onChange={(e) => setInternal(e.target.checked)} />
              Internal only
            </label>
            <button
              className="btn btn-primary"
              disabled={!title.trim()}
              onClick={async () => {
                await api.createTask(project.id, {
                  title,
                  is_internal: internal,
                  status: "todo",
                  priority,
                  due_date: dueDate || null,
                  assignee_membership_id: assignee || null,
                  assignee_name: assigneeName.trim() || null,
                  assignee_designation: assigneeDesignation.trim() || null,
                });
                setTitle("");
                setDueDate("");
                setAssignee("");
                setAssigneeName("");
                setAssigneeDesignation("");
                setInternal(false);
                load();
                toast("Task created");
              }}
            >
              Add task
            </button>
          </div>
        </div>
      )}

      {isAgency && isAdmin && (
        <div className="card team-panel">
          <h3>Project team</h3>
          <div className="team-list">
            {members.map((m) => (
              <div key={m.membership_id} className="team-member">
                <span>{m.full_name} <span className="muted">({formatRole(m.role)})</span></span>
                <button
                  className="btn btn-ghost btn-sm"
                  onClick={async () => {
                    await api.removeProjectMember(project.id, m.membership_id);
                    toast(`${m.full_name} removed from project`);
                    load();
                  }}
                >
                  Remove
                </button>
              </div>
            ))}
          </div>
          <div className="invite-row" style={{ marginTop: "0.75rem" }}>
            <select value={addMemberId} onChange={(e) => setAddMemberId(e.target.value)}>
              <option value="">Add team member…</option>
              {agencyMembers
                .filter((m) => !members.some((pm) => pm.membership_id === m.membership_id))
                .map((m) => (
                  <option key={m.membership_id} value={m.membership_id}>
                    {m.full_name}
                  </option>
                ))}
            </select>
            <button
              className="btn btn-secondary btn-sm"
              disabled={!addMemberId}
              onClick={async () => {
                await api.addProjectMember(project.id, addMemberId);
                setAddMemberId("");
                toast("Team member added");
                load();
              }}
            >
              Add
            </button>
          </div>
        </div>
      )}

      {isAgency && (
        <p className="board-hint">
          <span className="hint-icon">⠿</span> Drag cards between columns to update status — just like Trello.
        </p>
      )}

      <KanbanBoard
        tasks={tasks}
        isAgency={isAgency}
        selectedTaskId={selectedTaskId}
        onSelectTask={setSelectedTaskId}
        onMoveTask={moveTask}
      />

      {selectedTask && (
        <TaskDetail
          task={selectedTask}
          isAgency={isAgency}
          isClient={isClient}
          onUpdated={load}
          onClose={() => setSelectedTaskId(null)}
        />
      )}
    </AppLayout>
  );
}

function AcceptInvitePage() {
  const [searchParams] = useState(() => new URLSearchParams(window.location.search));
  const token = searchParams.get("token") || "";
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    try {
      const data = await api.acceptInvite(token, password, fullName);
      if (data.contexts.length === 1) {
        const ctx = data.contexts[0];
        const session = await api.session(data.email, ctx);
        localStorage.setItem("token", session.access_token);
        localStorage.setItem("role", session.role);
        localStorage.setItem("email", data.email);
        localStorage.setItem("fullName", data.full_name);
        localStorage.setItem("agencyName", ctx.client_name || ctx.agency_name);
        navigate("/");
      } else {
        navigate("/login");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not accept invite");
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-hero">
        <h1>Join your client portal</h1>
        <p>Set up your account to review project progress, approve deliverables, and collaborate with your agency team.</p>
      </div>
      <div className="auth-panel">
        <div className="auth-card">
          <h2>Create your account</h2>
          <p className="subtitle">You were invited to collaborate on AgencyDesk</p>
          {!token && <p className="error">Missing invite token in URL.</p>}
          <form className="auth-form" onSubmit={handleSubmit}>
            <div>
              <label>Full name</label>
              <input value={fullName} onChange={(e) => setFullName(e.target.value)} required />
            </div>
            <div>
              <label>Password</label>
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} />
            </div>
            {error && <p className="error">{error}</p>}
            <button className="btn btn-primary" type="submit" disabled={!token} style={{ width: "100%" }}>
              Accept invite
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}

function RequireAuth({ children }: { children: React.ReactNode }) {
  if (!localStorage.getItem("token")) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/portal" element={<LoginPage />} />
      <Route path="/accept-invite" element={<AcceptInvitePage />} />
      <Route
        path="/"
        element={
          <RequireAuth>
            <AppLayout>
              <HomePage />
            </AppLayout>
          </RequireAuth>
        }
      />
      <Route
        path="/clients"
        element={
          <RequireAuth>
            <AppLayout>
              <ClientsPage />
            </AppLayout>
          </RequireAuth>
        }
      />
      <Route
        path="/projects"
        element={
          <RequireAuth>
            <ProjectsPage />
          </RequireAuth>
        }
      />
      <Route
        path="/projects/:id"
        element={
          <RequireAuth>
            <ProjectPage />
          </RequireAuth>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
