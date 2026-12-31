import { useState, type ReactNode } from "react";
import {
  Activity,
  CalendarDays,
  ClipboardList,
  LayoutDashboard,
  LogOut,
  Menu,
  Pill,
  ShieldCheck,
  Stethoscope,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

export type RouteKey =
  | "overview"
  | "appointments"
  | "patients"
  | "triage"
  | "prescriptions"
  | "staff"
  | "audit";

const NAV_ITEMS: { key: RouteKey; label: string; icon: typeof LayoutDashboard; staffOnly?: boolean }[] = [
  { key: "overview", label: "Overview", icon: LayoutDashboard },
  { key: "appointments", label: "Appointments", icon: CalendarDays },
  { key: "patients", label: "Patients & EHR", icon: Users },
  { key: "triage", label: "Triage Queue", icon: Activity },
  { key: "prescriptions", label: "Prescriptions", icon: Pill },
  { key: "staff", label: "Staff & Shifts", icon: Stethoscope },
  { key: "audit", label: "Audit Log", icon: ShieldCheck, staffOnly: true },
];

interface AppShellProps {
  route: RouteKey;
  onNavigate: (next: RouteKey) => void;
  children: ReactNode;
}

export function AppShell({ route, onNavigate, children }: AppShellProps) {
  const { user, logout } = useAuth();
  const [drawerOpen, setDrawerOpen] = useState(false);

  const visibleItems = NAV_ITEMS.filter((item) => {
    if (!item.staffOnly) return true;
    return user?.role === "admin" || user?.role === "doctor";
  });

  function selectRoute(key: RouteKey) {
    onNavigate(key);
    setDrawerOpen(false);
  }

  return (
    <div className="shell">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <div
        className={`drawer-backdrop ${drawerOpen ? "open" : ""}`}
        aria-hidden="true"
        onClick={() => setDrawerOpen(false)}
      />

      <aside
        className={`sidebar no-print ${drawerOpen ? "open" : ""}`}
        aria-label="Primary navigation"
      >
        <div className="brand">
          <div className="brand-mark" aria-hidden="true">
            <ClipboardList size={18} />
          </div>
          <div>
            <div className="brand-name">Medico</div>
            <div className="brand-sub">Clinical Workspace</div>
          </div>
          <button
            type="button"
            className="btn-icon"
            aria-label="Close navigation menu"
            onClick={() => setDrawerOpen(false)}
            style={{ marginLeft: "auto", display: drawerOpen ? "inline-flex" : "none" }}
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>

        <nav>
          <ul className="nav-list">
            {visibleItems.map((item) => {
              const Icon = item.icon;
              return (
                <li key={item.key}>
                  <button
                    type="button"
                    className="nav-btn"
                    aria-current={route === item.key ? "page" : undefined}
                    onClick={() => selectRoute(item.key)}
                  >
                    <Icon size={17} aria-hidden="true" />
                    <span>{item.label}</span>
                  </button>
                </li>
              );
            })}
          </ul>
        </nav>

        <div className="sidebar-footer">
          {user && (
            <div className="user-chip">
              <strong>{user.full_name}</strong>
              <span>
                {user.role} · {user.department}
              </span>
            </div>
          )}
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={logout}
          >
            <LogOut size={14} aria-hidden="true" />
            Sign out
          </button>
        </div>
      </aside>

      <div className="workspace">
        <header className="topbar no-print">
          <button
            type="button"
            className="btn-icon"
            aria-label="Open navigation menu"
            onClick={() => setDrawerOpen(true)}
          >
            <Menu size={18} aria-hidden="true" />
          </button>
          <span className="brand-name" style={{ fontSize: "1.05rem" }}>
            Medico
          </span>
          <span className="badge badge-neutral" style={{ textTransform: "capitalize" }}>
            {user?.role}
          </span>
        </header>

        <main id="main-content" className="main-content">
          {children}
        </main>
      </div>
    </div>
  );
}
