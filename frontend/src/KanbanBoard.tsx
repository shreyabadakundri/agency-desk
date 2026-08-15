import { useMemo, useRef, useState } from "react";
import { Task } from "./api";
import { formatPriority, formatRelativeDue, formatStatus, getInitials, STATUS_ORDER, STATUS_THEME } from "./utils";

function assigneeColor(name: string) {
  const palette = ["#0079bf", "#d29034", "#89609e", "#519839", "#eb5a46", "#ff78cb", "#00c2e0"];
  let hash = 0;
  for (let i = 0; i < name.length; i++) hash = name.charCodeAt(i) + ((hash << 5) - hash);
  return palette[Math.abs(hash) % palette.length];
}

type KanbanBoardProps = {
  tasks: Task[];
  isAgency: boolean;
  selectedTaskId: string | null;
  onSelectTask: (id: string) => void;
  onMoveTask: (taskId: string, newStatus: string) => Promise<void>;
};

export function KanbanBoard({ tasks, isAgency, selectedTaskId, onSelectTask, onMoveTask }: KanbanBoardProps) {
  const [draggingId, setDraggingId] = useState<string | null>(null);
  const [dragOverColumn, setDragOverColumn] = useState<string | null>(null);
  const dragMovedRef = useRef(false);

  const tasksByStatus = useMemo(() => {
    const grouped: Record<string, Task[]> = {};
    STATUS_ORDER.forEach((s) => {
      grouped[s] = tasks.filter((t) => t.status === s);
    });
    return grouped;
  }, [tasks]);

  function handleDragStart(e: React.DragEvent, taskId: string) {
    if (!isAgency) return;
    dragMovedRef.current = false;
    e.dataTransfer.setData("text/task-id", taskId);
    e.dataTransfer.effectAllowed = "move";
    setDraggingId(taskId);
  }

  function handleDragEnd() {
    setDraggingId(null);
    setDragOverColumn(null);
  }

  async function handleDrop(e: React.DragEvent, targetStatus: string) {
    e.preventDefault();
    if (!isAgency) return;
    const taskId = e.dataTransfer.getData("text/task-id");
    setDragOverColumn(null);
    setDraggingId(null);
    if (!taskId) return;
    const task = tasks.find((t) => t.id === taskId);
    if (!task || task.status === targetStatus) return;
    await onMoveTask(taskId, targetStatus);
  }

  return (
    <div className="board trello-board">
      {STATUS_ORDER.map((status) => {
        const theme = STATUS_THEME[status];
        const columnTasks = tasksByStatus[status] || [];
        const isDropTarget = dragOverColumn === status && draggingId !== null;

        return (
          <div
            key={status}
            className={`board-column column-${status}${isDropTarget ? " drop-target" : ""}`}
            style={{ background: theme.column }}
            onDragOver={(e) => {
              if (!isAgency) return;
              e.preventDefault();
              e.dataTransfer.dropEffect = "move";
              setDragOverColumn(status);
            }}
            onDragLeave={(e) => {
              if (e.currentTarget.contains(e.relatedTarget as Node)) return;
              setDragOverColumn((prev) => (prev === status ? null : prev));
            }}
            onDrop={(e) => handleDrop(e, status)}
          >
            <div className="column-header" style={{ background: theme.header }}>
              <h3>{formatStatus(status)}</h3>
              <span className="column-count">{columnTasks.length}</span>
            </div>
            <div className="column-body">
              {isAgency && isDropTarget && (
                <div className="drop-placeholder">Drop card here</div>
              )}
              {columnTasks.map((task) => {
                const dueClass = task.due_date
                  ? formatRelativeDue(task.due_date)?.includes("overdue")
                    ? "overdue"
                    : formatRelativeDue(task.due_date)?.includes("today") ||
                        formatRelativeDue(task.due_date)?.includes("tomorrow")
                      ? "soon"
                      : ""
                  : "";
                const isDragging = draggingId === task.id;
                const assigneeInitials = task.assignee_name ? getInitials(task.assignee_name) : null;
                const avatarColor = task.assignee_name ? assigneeColor(task.assignee_name) : theme.accent;

                return (
                  <div
                    key={task.id}
                    className={`task-card trello-card priority-stripe-${task.priority}${selectedTaskId === task.id ? " selected" : ""}${isDragging ? " dragging" : ""}${isAgency ? " draggable" : ""}`}
                    draggable={isAgency}
                    onDragStart={(e) => handleDragStart(e, task.id)}
                    onDrag={(e) => {
                      if (e.clientX !== 0 || e.clientY !== 0) dragMovedRef.current = true;
                    }}
                    onDragEnd={handleDragEnd}
                    onClick={() => {
                      if (dragMovedRef.current) {
                        dragMovedRef.current = false;
                        return;
                      }
                      onSelectTask(task.id);
                    }}
                  >
                    {isAgency && (
                      <span className="card-drag-hint" title="Drag to move">
                        ⠿
                      </span>
                    )}
                    {task.is_internal && <span className="card-label internal-label">Internal</span>}
                    <h4>{task.title}</h4>
                    <div className="card-labels">
                      <span className={`card-label priority-${task.priority}`}>{formatPriority(task.priority)}</span>
                    </div>
                    <div className="task-card-footer">
                      {task.due_date && (
                        <span className={`due-chip ${dueClass}`}>{formatRelativeDue(task.due_date)}</span>
                      )}
                      {assigneeInitials && (
                        <span
                          className="assignee-avatar"
                          style={{ background: avatarColor }}
                          title={[task.assignee_name, task.assignee_designation].filter(Boolean).join(" · ")}
                        >
                          {assigneeInitials}
                        </span>
                      )}
                    </div>
                    {task.assignee_name && (
                      <p className="task-assignee card-assignee-name">{task.assignee_name}</p>
                    )}
                  </div>
                );
              })}
              {!columnTasks.length && !isDropTarget && (
                <p className="column-empty">Drop tasks here</p>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
