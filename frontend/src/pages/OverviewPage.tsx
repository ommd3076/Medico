import { useEffect, useState } from "react";
import { ArrowRight } from "lucide-react";
import { apiFetch } from "../api/client";
import type { RouteKey } from "../components/AppShell";
import { AcuityBadge, StatusBadge } from "../components/StatusBadge";
import type { Appointment, OverviewMetrics, TriageRecord } from "../types";

interface OverviewPageProps {
  onNavigate: (route: RouteKey) => void;
}

export function OverviewPage({ onNavigate }: OverviewPageProps) {
  const [metrics, setMetrics] = useState<OverviewMetrics | null>(null);
  const [triage, setTriage] = useState<TriageRecord[]>([]);
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      apiFetch<OverviewMetrics>("/api/analytics/overview"),
      apiFetch<TriageRecord[]>("/api/triage"),
      apiFetch<Appointment[]>("/api/appointments"),
    ])
      .then(([m, t, a]) => {
        setMetrics(m);
        setTriage(t);
        setAppointments(a);
      })
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load overview.")
      );
  }, []);

  if (error) {
    return (
      <div className="alert alert-danger" role="alert">
        {error}
      </div>
    );
  }

  const maxDept = Math.max(
    1,
    ...(metrics?.department_load.map((d) => d.total) ?? [1])
  );
  const maxAcuity = Math.max(
    1,
    ...(metrics?.triage_by_acuity.map((a) => a.count) ?? [1])
  );

  return (
    <div className="stack" style={{ gap: 24 }}>
      <header className="page-header">
        <div>
          <h1>Clinical Command Desk</h1>
          <p>Live census, priority triage queue, and department scheduling overview.</p>
        </div>
        <div className="header-actions">
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => onNavigate("triage")}
          >
            Open Triage
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => onNavigate("appointments")}
          >
            Manage Schedule
          </button>
        </div>
      </header>

      <section className="grid-4" aria-label="Key clinical metrics">
        <div className="kpi-card">
          <span className="kpi-label">Active Patients</span>
          <span className="kpi-value">{metrics?.kpis.active_patients ?? "—"}</span>
          <span className="kpi-note">Currently enrolled EHR charts</span>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Open Appointments</span>
          <span className="kpi-value">{metrics?.kpis.open_appointments ?? "—"}</span>
          <span className="kpi-note">Scheduled, checked-in &amp; active</span>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Waiting Triage</span>
          <span className="kpi-value">{metrics?.kpis.waiting_triage ?? "—"}</span>
          <span className="kpi-note">
            {metrics ? `${metrics.kpis.critical_triage} high-acuity (ESI 1–2)` : "Loading..."}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Active Prescriptions</span>
          <span className="kpi-value">{metrics?.kpis.active_prescriptions ?? "—"}</span>
          <span className="kpi-note">{metrics?.kpis.clinical_staff ?? "—"} clinicians on roster</span>
        </div>
      </section>

      <div className="grid-2">
        <section className="surface">
          <div className="surface-header">
            <h2>Priority Triage Queue</h2>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => onNavigate("triage")}
            >
              View all <ArrowRight size={14} aria-hidden="true" />
            </button>
          </div>
          <div className="stack" style={{ gap: 10 }}>
            {triage.slice(0, 4).map((item) => (
              <div
                key={item.id}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: 12,
                  padding: "10px 12px",
                  border: "1px solid var(--border-subtle)",
                  borderRadius: "var(--radius-sm)",
                }}
              >
                <div style={{ minWidth: 0 }}>
                  <div style={{ fontWeight: 600, fontSize: "0.9rem" }}>
                    {item.patient_name}{" "}
                    <span className="mono muted" style={{ fontSize: "0.78rem", fontWeight: 400 }}>
                      {item.patient_mrn}
                    </span>
                  </div>
                  <div className="secondary" style={{ fontSize: "0.82rem" }}>
                    {item.chief_complaint}
                  </div>
                </div>
                <div className="stack" style={{ gap: 4, alignItems: "flex-end" }}>
                  <AcuityBadge level={item.acuity_level} label={item.priority_label} />
                  <StatusBadge value={item.status} />
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="surface stack">
          <div>
            <h2>Department Load</h2>
            <p className="muted" style={{ fontSize: "0.82rem" }}>
              Appointments scheduled by clinical service line
            </p>
          </div>
          <div className="stack" style={{ gap: 12 }}>
            {metrics?.department_load.map((dept) => (
              <div key={dept.department} className="stack" style={{ gap: 4 }}>
                <div className="row" style={{ justifyContent: "space-between", fontSize: "0.86rem" }}>
                  <span style={{ fontWeight: 500 }}>{dept.department}</span>
                  <span className="tabular muted">
                    {dept.active} open / {dept.total} total
                  </span>
                </div>
                <div className="bar-track">
                  <div
                    className="bar-fill"
                    style={{ width: `${Math.round((dept.total / maxDept) * 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>

          <div style={{ paddingTop: 12, borderTop: "1px solid var(--border-subtle)" }}>
            <h3 style={{ marginBottom: 10 }}>Active Acuity Distribution (ESI)</h3>
            <div className="stack" style={{ gap: 8 }}>
              {metrics?.triage_by_acuity.map((bucket) => (
                <div key={bucket.level} className="row" style={{ gap: 10 }}>
                  <span className="mono tabular" style={{ width: 52, fontSize: "0.8rem" }}>
                    ESI-{bucket.level}
                  </span>
                  <div className="bar-track" style={{ flex: 1 }}>
                    <div
                      className="bar-fill"
                      style={{
                        width: `${Math.round((bucket.count / maxAcuity) * 100)}%`,
                        background:
                          bucket.level <= 2
                            ? "var(--danger)"
                            : bucket.level === 3
                            ? "var(--warning)"
                            : "var(--accent)",
                      }}
                    />
                  </div>
                  <span className="tabular" style={{ width: 22, textAlign: "right", fontSize: "0.82rem" }}>
                    {bucket.count}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </section>
      </div>

      <section className="surface">
        <div className="surface-header">
          <h2>Upcoming Appointments</h2>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => onNavigate("appointments")}
          >
            Full schedule <ArrowRight size={14} aria-hidden="true" />
          </button>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Time (UTC)</th>
                <th>Patient</th>
                <th>Provider</th>
                <th>Department</th>
                <th>Room</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {appointments.slice(0, 5).map((apt) => (
                <tr key={apt.id}>
                  <td className="mono tabular" style={{ fontSize: "0.82rem" }}>
                    {new Date(apt.scheduled_start).toISOString().slice(0, 16).replace("T", " ")}
                  </td>
                  <td>
                    <strong>{apt.patient_name}</strong>
                    <div className="muted mono" style={{ fontSize: "0.75rem" }}>
                      {apt.patient_mrn}
                    </div>
                  </td>
                  <td>{apt.provider_name}</td>
                  <td>{apt.department}</td>
                  <td className="tabular">{apt.room}</td>
                  <td>
                    <StatusBadge value={apt.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
