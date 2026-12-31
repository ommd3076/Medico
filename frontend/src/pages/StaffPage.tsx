import { useEffect, useState } from "react";
import { apiFetch } from "../api/client";
import { useToast } from "../context/ToastContext";
import type { StaffMember } from "../types";

export function StaffPage() {
  const { notify } = useToast();
  const [staff, setStaff] = useState<StaffMember[]>([]);

  useEffect(() => {
    apiFetch<StaffMember[]>("/api/staff")
      .then(setStaff)
      .catch((err) => notify(err.message, "error"));
  }, [notify]);

  return (
    <div className="stack" style={{ gap: 20 }}>
      <header className="page-header">
        <div>
          <h1>Staff Directory &amp; Shifts</h1>
          <p>Clinician roster, assigned service wings, and active appointment load.</p>
        </div>
      </header>

      <div className="grid-2">
        {staff.map((member) => (
          <section key={member.id} className="surface stack" style={{ gap: 12 }}>
            <div className="row" style={{ justifyContent: "space-between", alignItems: "flex-start" }}>
              <div>
                <h2>{member.full_name}</h2>
                <div className="muted" style={{ fontSize: "0.84rem" }}>
                  {member.department} {member.specialty ? `· ${member.specialty}` : ""}
                </div>
                <div className="mono muted" style={{ fontSize: "0.78rem" }}>{member.email}</div>
              </div>
              <span className="badge badge-accent" style={{ textTransform: "capitalize" }}>
                {member.role}
              </span>
            </div>

            <div className="row" style={{ justifyContent: "space-between", fontSize: "0.85rem" }}>
              <span className="secondary">Open appointments</span>
              <strong className="tabular">{member.upcoming_appointments}</strong>
            </div>

            <div style={{ borderTop: "1px solid var(--border-subtle)", paddingTop: 10 }}>
              <h3 style={{ marginBottom: 6 }}>Scheduled Shifts</h3>
              {member.shifts.length === 0 ? (
                <p className="muted" style={{ fontSize: "0.82rem" }}>No shifts assigned yet.</p>
              ) : (
                <div className="stack" style={{ gap: 6 }}>
                  {member.shifts.map((shift) => (
                    <div key={shift.id} className="row" style={{ justifyContent: "space-between", fontSize: "0.83rem" }}>
                      <span>
                        <strong>{shift.day_of_week}</strong> ·{" "}
                        <span className="mono tabular">{shift.shift_start}–{shift.shift_end}</span>
                      </span>
                      <span className="muted">{shift.clinic_room} ({shift.max_slots} slots)</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}
