import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, Overview } from "../api";
import { formatStatus, STATUS_ORDER } from "../utils";
import { useAuth } from "../hooks";

export function HomePage() {
  const { isClient, isAgency } = useAuth();
  const [overview, setOverview] = useState<Overview | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.overview().then(setOverview).catch((e) => setError(e.message));
  }, []);

  if (error) return <p className="error">{error}</p>;
  if (!overview) return <div className="loading-state">Loading dashboard…</div>;

  const done = overview.task_counts_by_status.done || 0;
  const progress = overview.task_count ? Math.round((done / overview.task_count) * 100) : 0;

  return (
    <>
      <div className="page-header">
        <div>
          <h1>{isClient ? "Welcome to your portal" : "Workspace overview"}</h1>
          <p>
            {isClient
              ? "Review project progress, approve deliverables, and stay aligned with your agency."
              : "Track active work, hours logged, and team progress across all projects."}
          </p>
        </div>
        <Link to="/projects" className="btn btn-primary">
          View all projects →
        </Link>
      </div>

      <div className="stats-row">
        <div className="card stat-card accent">
          <div className="stat-label">Active projects</div>
          <div className="stat-value">{overview.project_count}</div>
        </div>
        <div className="card stat-card">
          <div className="stat-label">{isClient ? "Visible tasks" : "Total tasks"}</div>
          <div className="stat-value">{overview.task_count}</div>
        </div>
        <div className="card stat-card">
          <div className="stat-label">Hours logged</div>
          <div className="stat-value">{overview.total_hours_logged.toFixed(1)}</div>
        </div>
        {isClient && overview.pending_file_approvals > 0 && (
          <div className="card stat-card highlight-warning">
            <div className="stat-label">Awaiting your review</div>
            <div className="stat-value">{overview.pending_file_approvals}</div>
          </div>
        )}
        {isAgency && (
          <div className="card stat-card">
            <div className="stat-label">Completion rate</div>
            <div className="stat-value">{progress}%</div>
          </div>
        )}
      </div>

      {isAgency && (
        <div className="card progress-card">
          <div className="progress-header">
            <span>Overall progress</span>
            <strong>{progress}% complete</strong>
          </div>
          <div className="progress-bar">
            <div className="progress-fill" style={{ width: `${progress}%` }} />
          </div>
        </div>
      )}

      <div className="two-col">
        <div className="card panel-card">
          <h3>Tasks by status</h3>
          <div className="status-bars">
            {STATUS_ORDER.map((status) => {
              const count = overview.task_counts_by_status[status] || 0;
              const pct = overview.task_count ? (count / overview.task_count) * 100 : 0;
              return (
                <div key={status} className="status-bar-row">
                  <span className="status-bar-label">{formatStatus(status)}</span>
                  <div className="status-bar-track">
                    <div className={`status-bar-fill status-${status}`} style={{ width: `${pct}%` }} />
                  </div>
                  <span className="status-bar-count">{count}</span>
                </div>
              );
            })}
          </div>
        </div>

        <div className="card panel-card">
          <h3>Quick access</h3>
          <div className="quick-links">
            {overview.projects.map((p) => (
              <Link key={p.id} to={`/projects/${p.id}`} className="quick-link">
                <span>{p.name}</span>
                <span className="quick-link-arrow">→</span>
              </Link>
            ))}
            {!overview.projects.length && <p className="muted">No projects yet.</p>}
          </div>
        </div>
      </div>
    </>
  );
}
