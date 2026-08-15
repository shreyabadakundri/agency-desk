export const STATUS_LABELS: Record<string, string> = {
  todo: "To Do",
  in_progress: "In Progress",
  review: "In Review",
  done: "Done",
};

export const STATUS_ORDER = ["todo", "in_progress", "review", "done"];

export const STATUS_THEME: Record<
  string,
  { label: string; header: string; column: string; accent: string; stat: string }
> = {
  todo: {
    label: "To Do",
    header: "linear-gradient(135deg, #0079bf 0%, #026aa7 100%)",
    column: "#e4f0f6",
    accent: "#0079bf",
    stat: "#0079bf",
  },
  in_progress: {
    label: "In Progress",
    header: "linear-gradient(135deg, #d29034 0%, #b8860b 100%)",
    column: "#fdf3e0",
    accent: "#d29034",
    stat: "#d29034",
  },
  review: {
    label: "In Review",
    header: "linear-gradient(135deg, #89609e 0%, #6b4c7a 100%)",
    column: "#f0e6f5",
    accent: "#89609e",
    stat: "#89609e",
  },
  done: {
    label: "Done",
    header: "linear-gradient(135deg, #519839 0%, #3d7a2a 100%)",
    column: "#e7f5e3",
    accent: "#519839",
    stat: "#519839",
  },
};

export const PRIORITY_THEME: Record<string, { bg: string; color: string; stripe: string }> = {
  high: { bg: "#fee2e2", color: "#b91c1c", stripe: "#ef4444" },
  medium: { bg: "#fef3c7", color: "#b45309", stripe: "#f59e0b" },
  low: { bg: "#dbeafe", color: "#1d4ed8", stripe: "#3b82f6" },
};

export const PRIORITY_LABELS: Record<string, string> = {
  low: "Low",
  medium: "Medium",
  high: "High",
};

export const ROLE_LABELS: Record<string, string> = {
  agency_admin: "Admin",
  agency_member: "Team Member",
  client_user: "Client",
};

export function formatStatus(status: string) {
  return STATUS_LABELS[status] || status;
}

export function formatPriority(priority: string) {
  return PRIORITY_LABELS[priority] || priority;
}

export function formatRole(role: string) {
  return ROLE_LABELS[role] || role;
}

export function formatDate(value: string | null) {
  if (!value) return "No due date";
  return new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric" }).format(
    new Date(value + "T00:00:00")
  );
}

export function formatDateTime(value: string) {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  }).format(new Date(value));
}

export function formatRelativeDue(value: string | null) {
  if (!value) return null;
  const due = new Date(value + "T00:00:00");
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const diff = Math.ceil((due.getTime() - today.getTime()) / (1000 * 60 * 60 * 24));
  if (diff < 0) return `${Math.abs(diff)}d overdue`;
  if (diff === 0) return "Due today";
  if (diff === 1) return "Due tomorrow";
  if (diff <= 7) return `Due in ${diff} days`;
  return formatDate(value);
}

export function getInitials(name: string) {
  return name
    .split(" ")
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
}

export function approvalLabel(status: string) {
  if (status === "approved") return "Approved";
  if (status === "needs_changes") return "Changes requested";
  return "Awaiting review";
}
