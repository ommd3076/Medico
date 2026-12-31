import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Download, Plus } from "lucide-react";
import { apiFetch, downloadAuthenticatedCsv } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { Modal } from "../components/Modal";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { Appointment, Patient, StaffMember } from "../types";

const NEXT_STATUS: Record<string, string | null> = {
  scheduled: "checked_in",
  checked_in: "in_progress",
  in_progress: "completed",
  completed: null,
  cancelled: "scheduled",
};

export function AppointmentsPage() {
  const { canEditClinical } = useAuth();
  const { notify } = useToast();
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [staff, setStaff] = useState<StaffMember[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [formError, setFormError] = useState("");

  const [patientId, setPatientId] = useState("");
  const [providerId, setProviderId] = useState("");
  const [department, setDepartment] = useState("Cardiology");
  const [reason, setReason] = useState("");
  const [scheduledStart, setScheduledStart] = useState("2027-01-12T10:00");
  const [duration, setDuration] = useState(30);
  const [room, setRoom] = useState("Cardio 201");

  const load = useCallback(() => {
    const query = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : "";
    Promise.all([
      apiFetch<Appointment[]>(`/api/appointments${query}`),
      apiFetch<Patient[]>("/api/patients"),
      apiFetch<StaffMember[]>("/api/staff"),
    ])
      .then(([apts, pats, team]) => {
        setAppointments(apts);
        setPatients(pats);
        setStaff(team.filter((m) => m.role === "doctor" || m.role === "nurse"));
        if (!patientId && pats[0]) setPatientId(pats[0].id);
        const firstDoc = team.find((m) => m.role === "doctor");
        if (!providerId && firstDoc) setProviderId(firstDoc.id);
      })
      .catch((err) => notify(err.message, "error"));
  }, [statusFilter, notify, patientId, providerId]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleCreate(event: FormEvent) {
    event.preventDefault();
    setFormError("");
    try {
      await apiFetch("/api/appointments", {
        method: "POST",
        body: JSON.stringify({
          patient_id: patientId,
          provider_id: providerId,
          department,
          reason,
          scheduled_start: `${scheduledStart}:00+00:00`,
          duration_minutes: Number(duration),
          room,
        }),
      });
      notify("Appointment scheduled.", "success");
      setModalOpen(false);
      setReason("");
      load();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Could not create appointment.");
    }
  }

  async function transitionStatus(id: string, nextStatus: string) {
    try {
      await apiFetch(`/api/appointments/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ status: nextStatus }),
      });
      notify(`Appointment updated to ${nextStatus.replaceAll("_", " ")}.`, "success");
      load();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Status update failed.", "error");
    }
  }

  return (
    <div className="stack" style={{ gap: 20 }}>
      <header className="page-header">
        <div>
          <h1>Appointments &amp; Scheduling</h1>
          <p>Conflict-checked provider calendar with strict status workflow transitions.</p>
        </div>
        <div className="header-actions">
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => downloadAuthenticatedCsv("/api/exports/appointments.csv", "medico-appointments.csv")}
          >
            <Download size={15} aria-hidden="true" /> Export CSV
          </button>
          {canEditClinical && (
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => {
                setFormError("");
                setModalOpen(true);
              }}
            >
              <Plus size={15} aria-hidden="true" /> New Appointment
            </button>
          )}
        </div>
      </header>

      <div className="row">
        <label htmlFor="apt-filter" className="muted" style={{ fontSize: "0.85rem" }}>
          Filter status:
        </label>
        <select
          id="apt-filter"
          className="select"
          style={{ width: 200 }}
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          <option value="">All statuses</option>
          <option value="scheduled">Scheduled</option>
          <option value="checked_in">Checked in</option>
          <option value="in_progress">In progress</option>
          <option value="completed">Completed</option>
          <option value="cancelled">Cancelled</option>
        </select>
      </div>

      {appointments.length === 0 ? (
        <div className="surface">
          <EmptyState
            title="No appointments match"
            description="Adjust the status filter or schedule a new patient visit."
            action={
              canEditClinical ? (
                <button type="button" className="btn btn-primary" onClick={() => setModalOpen(true)}>
                  Schedule visit
                </button>
              ) : undefined
            }
          />
        </div>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Time (UTC)</th>
                <th>Patient</th>
                <th>Provider</th>
                <th>Reason</th>
                <th>Room</th>
                <th>Status</th>
                {canEditClinical && <th>Action</th>}
              </tr>
            </thead>
            <tbody>
              {appointments.map((apt) => {
                const next = NEXT_STATUS[apt.status];
                return (
                  <tr key={apt.id}>
                    <td className="mono tabular" style={{ fontSize: "0.82rem" }}>
                      {new Date(apt.scheduled_start).toISOString().slice(0, 16).replace("T", " ")}
                      <div className="muted">{apt.duration_minutes} min</div>
                    </td>
                    <td>
                      <strong>{apt.patient_name}</strong>
                      <div className="mono muted" style={{ fontSize: "0.75rem" }}>
                        {apt.patient_mrn}
                      </div>
                    </td>
                    <td>
                      {apt.provider_name}
                      <div className="muted" style={{ fontSize: "0.78rem" }}>{apt.department}</div>
                    </td>
                    <td>{apt.reason}</td>
                    <td className="tabular">{apt.room}</td>
                    <td>
                      <StatusBadge value={apt.status} />
                    </td>
                    {canEditClinical && (
                      <td>
                        <div className="row" style={{ gap: 6 }}>
                          {next && (
                            <button
                              type="button"
                              className="btn btn-secondary btn-sm"
                              onClick={() => transitionStatus(apt.id, next)}
                            >
                              Mark {next.replaceAll("_", " ")}
                            </button>
                          )}
                          {apt.status !== "cancelled" && apt.status !== "completed" && (
                            <button
                              type="button"
                              className="btn btn-danger btn-sm"
                              onClick={() => transitionStatus(apt.id, "cancelled")}
                            >
                              Cancel
                            </button>
                          )}
                        </div>
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      <Modal open={modalOpen} title="Schedule Appointment" onClose={() => setModalOpen(false)}>
        <form onSubmit={handleCreate} className="stack">
          {formError && (
            <div className="alert alert-danger" role="alert">
              {formError}
            </div>
          )}
          <div className="grid-2">
            <div className="field">
              <label htmlFor="apt-patient">Patient</label>
              <select id="apt-patient" className="select" value={patientId} onChange={(e) => setPatientId(e.target.value)} required>
                {patients.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.full_name} ({p.mrn})
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="apt-provider">Provider</label>
              <select id="apt-provider" className="select" value={providerId} onChange={(e) => setProviderId(e.target.value)} required>
                {staff.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.full_name} ({m.department})
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className="grid-2">
            <div className="field">
              <label htmlFor="apt-dept">Department</label>
              <input id="apt-dept" className="input" value={department} onChange={(e) => setDepartment(e.target.value)} required />
            </div>
            <div className="field">
              <label htmlFor="apt-room">Room</label>
              <input id="apt-room" className="input" value={room} onChange={(e) => setRoom(e.target.value)} required />
            </div>
          </div>
          <div className="grid-2">
            <div className="field">
              <label htmlFor="apt-start">Start (UTC)</label>
              <input id="apt-start" type="datetime-local" className="input" value={scheduledStart} onChange={(e) => setScheduledStart(e.target.value)} required />
            </div>
            <div className="field">
              <label htmlFor="apt-dur">Duration (min)</label>
              <input id="apt-dur" type="number" min={10} max={240} className="input" value={duration} onChange={(e) => setDuration(Number(e.target.value))} required />
            </div>
          </div>
          <div className="field">
            <label htmlFor="apt-reason">Reason for visit</label>
            <input id="apt-reason" className="input" value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Follow-up consultation" required />
          </div>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary">
              Schedule Visit
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
