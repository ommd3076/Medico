import { useState } from "react";
import { AppShell, type RouteKey } from "./components/AppShell";
import { useAuth } from "./context/AuthContext";
import { AppointmentsPage } from "./pages/AppointmentsPage";
import { AuditPage } from "./pages/AuditPage";
import { LoginPage } from "./pages/LoginPage";
import { OverviewPage } from "./pages/OverviewPage";
import { PatientsPage } from "./pages/PatientsPage";
import { PrescriptionsPage } from "./pages/PrescriptionsPage";
import { StaffPage } from "./pages/StaffPage";
import { TriagePage } from "./pages/TriagePage";

export function App() {
  const { user, loading } = useAuth();
  const [route, setRoute] = useState<RouteKey>("overview");

  if (loading) {
    return (
      <main style={{ minHeight: "100dvh", display: "grid", placeItems: "center" }}>
        <p className="muted">Loading clinical workspace…</p>
      </main>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  return (
    <AppShell route={route} onNavigate={setRoute}>
      {route === "overview" && <OverviewPage onNavigate={setRoute} />}
      {route === "appointments" && <AppointmentsPage />}
      {route === "patients" && <PatientsPage />}
      {route === "triage" && <TriagePage />}
      {route === "prescriptions" && <PrescriptionsPage />}
      {route === "staff" && <StaffPage />}
      {route === "audit" && <AuditPage />}
    </AppShell>
  );
}
