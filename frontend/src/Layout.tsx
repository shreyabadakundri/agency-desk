import { Link, NavLink } from "react-router-dom";
import { formatRole, getInitials } from "./utils";
import { useAuth } from "./hooks";

export function AppLayout({ children }: { children: React.ReactNode }) {
  const { role, email, fullName, agencyName, isClient, isAdmin } = useAuth();

  function logout() {
    localStorage.clear();
    window.location.href = "/login";
  }

  return (
    <div className="layout">
      <aside className={`sidebar${isClient ? " client-portal" : ""}`}>
        <div className="brand">
          <div className="brand-mark">AgencyDesk</div>
          <div className="brand-sub">{isClient ? "Client Portal" : agencyName}</div>
        </div>
        <nav className="nav-section">
          <div className="nav-label">Workspace</div>
          <NavLink to="/" end className={({ isActive }) => `nav-item${isActive ? " active" : ""}`}>
            <span className="nav-icon">◉</span> Dashboard
          </NavLink>
          <NavLink to="/projects" className={({ isActive }) => `nav-item${isActive ? " active" : ""}`}>
            <span className="nav-icon">▦</span> Projects
          </NavLink>
          {isAdmin && (
            <NavLink to="/clients" className={({ isActive }) => `nav-item${isActive ? " active" : ""}`}>
              <span className="nav-icon">◈</span> Clients
            </NavLink>
          )}
        </nav>
        <div className="sidebar-footer">
          <div className="user-chip">
            <div className="avatar">{getInitials(fullName)}</div>
            <div>
              <div className="user-name">{fullName}</div>
              <div className="user-meta">
                {formatRole(role)} · {email}
              </div>
            </div>
          </div>
          <button className="btn btn-ghost sidebar-logout" onClick={logout}>
            Sign out
          </button>
        </div>
      </aside>
      <main className="main">
        <div className="top-bar">
          <span className="top-bar-crumb">{isClient ? "Client workspace" : agencyName}</span>
          <Link to="/projects" className="btn btn-secondary btn-sm">
            + New task
          </Link>
        </div>
        {children}
      </main>
    </div>
  );
}
