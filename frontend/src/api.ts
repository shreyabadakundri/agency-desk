export interface ContextOption {
  context_type: "agency" | "client";
  agency_id: string;
  agency_name: string;
  role: string;
  membership_id?: string;
  client_id?: string;
  client_name?: string;
}

export interface LoginResponse {
  user_id: string;
  email: string;
  full_name: string;
  contexts: ContextOption[];
}

export interface Project {
  id: string;
  name: string;
  description: string | null;
  client_id: string;
  client_name?: string | null;
  agency_id: string;
}

export interface Task {
  id: string;
  project_id: string;
  title: string;
  description: string | null;
  status: string;
  priority: string;
  assignee_membership_id: string | null;
  assignee_name: string | null;
  assignee_designation: string | null;
  due_date: string | null;
  is_internal: boolean;
  created_at: string;
}

export interface Comment {
  id: string;
  task_id: string;
  body: string;
  is_internal: boolean;
  author_user_id: string;
  author_name: string;
  created_at: string;
}

export interface TimeEntry {
  id: string;
  task_id: string;
  duration_hours: number;
  note: string | null;
  entry_date: string;
  user_id: string;
  user_name: string;
}

export interface FileAttachment {
  id: string;
  task_id: string;
  filename: string;
  is_internal: boolean;
  approval_status: string;
  uploaded_by_user_id: string;
  created_at: string;
}

export interface Dashboard {
  task_counts_by_status: Record<string, number>;
  total_hours_logged: number;
  visible_task_count: number;
}

export interface ProjectMember {
  membership_id: string;
  user_id: string;
  full_name: string;
  email: string;
  role: string;
}

export interface Client {
  id: string;
  name: string;
  agency_id: string;
}

export interface Overview {
  project_count: number;
  task_count: number;
  task_counts_by_status: Record<string, number>;
  total_hours_logged: number;
  pending_file_approvals: number;
  projects: { id: string; name: string; client_id: string }[];
}

const API = "/api";

function authHeaders(): HeadersInit {
  const token = localStorage.getItem("token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    const detail = err.detail;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail) || "Request failed");
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  login: (email: string, password: string) =>
    request<LoginResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  acceptInvite: (token: string, password: string, full_name: string) =>
    request<LoginResponse>("/auth/accept-invite", {
      method: "POST",
      body: JSON.stringify({ token, password, full_name }),
    }),

  session: (email: string, ctx: ContextOption) =>
    request<{ access_token: string; role: string }>("/auth/session", {
      method: "POST",
      body: JSON.stringify({
        email,
        context_type: ctx.context_type,
        agency_id: ctx.agency_id,
        membership_id: ctx.membership_id,
        client_id: ctx.client_id,
      }),
    }),

  projects: () => request<Project[]>("/projects"),
  overview: () => request<Overview>("/overview"),
  project: (id: string) => request<Project>(`/projects/${id}`),
  clients: () => request<Client[]>("/clients"),
  createProject: (data: { client_id: string; name: string; description?: string }) =>
    request<Project>("/projects", { method: "POST", body: JSON.stringify(data) }),

  dashboard: (projectId: string) => request<Dashboard>(`/projects/${projectId}/dashboard`),
  tasks: (projectId: string, params?: { search?: string; status?: string }) => {
    const qs = new URLSearchParams();
    if (params?.search) qs.set("search", params.search);
    if (params?.status) qs.set("status", params.status);
    const q = qs.toString();
    return request<Task[]>(`/projects/${projectId}/tasks${q ? `?${q}` : ""}`);
  },
  createTask: (projectId: string, data: Record<string, unknown>) =>
    request<Task>(`/projects/${projectId}/tasks`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  updateTask: (taskId: string, data: Record<string, unknown>) =>
    request<Task>(`/tasks/${taskId}`, { method: "PATCH", body: JSON.stringify(data) }),

  projectMembers: (projectId: string) => request<ProjectMember[]>(`/projects/${projectId}/members`),
  agencyMembers: () => request<ProjectMember[]>("/memberships"),
  addProjectMember: (projectId: string, membershipId: string) =>
    request<ProjectMember>(`/projects/${projectId}/members`, {
      method: "POST",
      body: JSON.stringify({ membership_id: membershipId }),
    }),
  removeProjectMember: (projectId: string, membershipId: string) =>
    request<{ ok: boolean }>(`/projects/${projectId}/members/${membershipId}`, { method: "DELETE" }),
  inviteClient: (clientId: string, email: string) =>
    request<{ id: string; email: string; token: string }>(`/clients/${clientId}/invites`, {
      method: "POST",
      body: JSON.stringify({ email }),
    }),

  comments: (taskId: string) => request<Comment[]>(`/tasks/${taskId}/comments`),
  addComment: (taskId: string, body: string, is_internal = false) =>
    request<Comment>(`/tasks/${taskId}/comments`, {
      method: "POST",
      body: JSON.stringify({ body, is_internal }),
    }),
  timeEntries: (taskId: string) => request<TimeEntry[]>(`/tasks/${taskId}/time-entries`),
  addTimeEntry: (taskId: string, data: { duration_hours: number; note?: string; entry_date: string }) =>
    request<TimeEntry>(`/tasks/${taskId}/time-entries`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  files: (taskId: string) => request<FileAttachment[]>(`/tasks/${taskId}/files`),
  uploadFile: async (taskId: string, file: File, is_internal: boolean) => {
    const form = new FormData();
    form.append("file", file);
    form.append("is_internal", String(is_internal));
    const res = await fetch(`${API}/tasks/${taskId}/files`, {
      method: "POST",
      headers: authHeaders(),
      body: form,
    });
    if (!res.ok) throw new Error("Upload failed");
    return res.json() as Promise<FileAttachment>;
  },
  fileDownloadUrl: (fileId: string) => `${API}/files/${fileId}/download`,
  approveFile: (fileId: string, approval_status: "approved" | "needs_changes") =>
    request<FileAttachment>(`/files/${fileId}/approval`, {
      method: "PATCH",
      body: JSON.stringify({ approval_status }),
    }),
};
