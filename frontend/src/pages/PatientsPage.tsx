import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ArrowLeft, Download, Plus, Search } from "lucide-react";
import { apiFetch, downloadAuthenticatedCsv } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { Modal } from "../components/Modal";
import { StatusBadge } from "../components/StatusBadge";
import { VitalsSparkline } from "../components/VitalsSparkline";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { Patient, PatientChart } from "../types";

export function PatientsPage() {
  const { canEditClinical } = useAuth();
  const { notify } = useToast();
  const [patients, setPatients] = useState<Patient[]>([]);
  const [query, setQuery] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [chart, setChart] = useState<PatientChart | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [vitalOpen, setVitalOpen] = useState(false);
  const [noteOpen, setNoteOpen] = useState(false);

  const [newName, setNewName] = useState("");
  const [newDob, setNewDob] = useState("1995-05-15");
  const [newSex, setNewSex] = useState<"female" | "male" | "other">("female");
  const [newBlood, setNewBlood] = useState("O+");
  const [newPhone, setNewPhone] = useState("");
  const [newEmail, setNewEmail] = useState("");

  const [hr, setHr] = useState(76);
  const [sbp, setSbp] = useState(122);
  const [dbp, setDbp] = useState(78);
  const [temp, setTemp] = useState(36.7);
  const [spo2, setSpo2] = useState(98);
  const [rr, setRr] = useState(15);

  const [noteType, setNoteType] = useState<"soap" | "progress" | "discharge" | "triage">("soap");
  const [noteSummary, setNoteSummary] = useState("");
  const [noteContent, setNoteContent] = useState("");

  const loadList = useCallback(() => {
    const qs = query.trim() ? `?q=${encodeURIComponent(query.trim())}` : "";
    apiFetch<Patient[]>(`/api/patients${qs}`)
      .then(setPatients)
      .catch((err) => notify(err.message, "error"));
  }, [query, notify]);

  const loadChart = useCallback(
    (id: string) => {
      apiFetch<PatientChart>(`/api/patients/${id}`)
        .then(setChart)
        .catch((err) => notify(err.message, "error"));
    },
    [notify]
  );

  useEffect(() => {
    loadList();
  }, [loadList]);

  useEffect(() => {
    if (selectedId) loadChart(selectedId);
  }, [selectedId, loadChart]);

  async function handleCreatePatient(e: FormEvent) {
    e.preventDefault();
    try {
      const created = await apiFetch<Patient>("/api/patients", {
        method: "POST",
        body: JSON.stringify({
          full_name: newName,
          date_of_birth: newDob,
          sex: newSex,
          blood_type: newBlood,
          phone: newPhone,
          email: newEmail,
        }),
      });
      notify("Patient chart created.", "success");
      setCreateOpen(false);
      setNewName("");
      setNewPhone("");
      setNewEmail("");
      loadList();
      setSelectedId(created.id);
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to add patient.", "error");
    }
  }

  async function handleRecordVitals(e: FormEvent) {
    e.preventDefault();
    if (!selectedId) return;
    try {
      await apiFetch(`/api/patients/${selectedId}/vitals`, {
        method: "POST",
        body: JSON.stringify({
          heart_rate_bpm: Number(hr),
          systolic_bp: Number(sbp),
          diastolic_bp: Number(dbp),
          temperature_c: Number(temp),
          spo2_pct: Number(spo2),
          respiratory_rate: Number(rr),
        }),
      });
      notify("Vitals recorded.", "success");
      setVitalOpen(false);
      loadChart(selectedId);
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to record vitals.", "error");
    }
  }

  async function handleAddNote(e: FormEvent) {
    e.preventDefault();
    if (!selectedId) return;
    try {
      await apiFetch(`/api/patients/${selectedId}/notes`, {
        method: "POST",
        body: JSON.stringify({
          note_type: noteType,
          summary: noteSummary,
          content: noteContent,
        }),
      });
      notify("Clinical note saved.", "success");
      setNoteOpen(false);
      setNoteSummary("");
      setNoteContent("");
      loadChart(selectedId);
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to add note.", "error");
    }
  }

  if (selectedId && chart) {
    return (
      <div className="stack" style={{ gap: 20 }}>
        <div className="page-header">
          <div className="stack" style={{ gap: 6 }}>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              style={{ width: "fit-content" }}
              onClick={() => {
                setSelectedId(null);
                setChart(null);
              }}
            >
              <ArrowLeft size={14} aria-hidden="true" /> Back to directory
            </button>
            <h1>{chart.full_name}</h1>
            <p className="mono" style={{ fontSize: "0.84rem" }}>
              {chart.mrn} · DOB {chart.date_of_birth} · {chart.sex} · Blood {chart.blood_type}
            </p>
          </div>
          {canEditClinical && (
            <div className="header-actions">
              <button type="button" className="btn btn-secondary" onClick={() => setNoteOpen(true)}>
                Add Note
              </button>
              <button type="button" className="btn btn-primary" onClick={() => setVitalOpen(true)}>
                <Plus size={15} aria-hidden="true" /> Record Vitals
              </button>
            </div>
          )}
        </div>

        <section className="grid-4" aria-label="Vitals trend sparklines">
          <VitalsSparkline label="Heart Rate" unit="bpm" values={chart.vitals.map((v) => v.heart_rate_bpm)} />
          <VitalsSparkline label="Systolic BP" unit="mmHg" values={chart.vitals.map((v) => v.systolic_bp)} stroke="#14212B" />
          <VitalsSparkline label="SpO2" unit="%" values={chart.vitals.map((v) => v.spo2_pct)} stroke="#067647" />
          <VitalsSparkline label="Temperature" unit="°C" values={chart.vitals.map((v) => v.temperature_c)} stroke="#B45309" />
        </section>

        <div className="grid-2">
          <section className="surface stack">
            <h2>Allergies</h2>
            {chart.allergies.length === 0 ? (
              <p className="muted">No known drug or environmental allergies recorded.</p>
            ) : (
              chart.allergies.map((a) => (
                <div key={a.id} className="row" style={{ justifyContent: "space-between", paddingBottom: 8, borderBottom: "1px solid var(--border-subtle)" }}>
                  <div>
                    <strong>{a.substance}</strong>
                    <div className="muted" style={{ fontSize: "0.82rem" }}>{a.reaction}</div>
                  </div>
                  <StatusBadge value={a.severity} />
                </div>
              ))
            )}

            <h2 style={{ marginTop: 12 }}>Active Conditions</h2>
            {chart.conditions.length === 0 ? (
              <p className="muted">No chronic or active diagnoses recorded.</p>
            ) : (
              chart.conditions.map((c) => (
                <div key={c.id} className="row" style={{ justifyContent: "space-between" }}>
                  <div>
                    <strong>{c.name}</strong>{" "}
                    {c.icd_code && <span className="mono muted" style={{ fontSize: "0.78rem" }}>{c.icd_code}</span>}
                  </div>
                  <StatusBadge value={c.status} />
                </div>
              ))
            )}
          </section>

          <section className="surface stack">
            <h2>Clinical Notes</h2>
            {chart.notes.length === 0 ? (
              <p className="muted">No clinical notes yet.</p>
            ) : (
              chart.notes.map((n) => (
                <article key={n.id} style={{ paddingBottom: 12, borderBottom: "1px solid var(--border-subtle)" }}>
                  <div className="row" style={{ justifyContent: "space-between", marginBottom: 4 }}>
                    <strong>{n.summary}</strong>
                    <span className="badge badge-neutral">{n.note_type}</span>
                  </div>
                  <p className="secondary" style={{ fontSize: "0.87rem" }}>{n.content}</p>
                  <div className="muted" style={{ fontSize: "0.76rem", marginTop: 4 }}>
                    {n.author_name ?? "Clinician"} · {new Date(n.created_at).toISOString().slice(0, 16).replace("T", " ")} UTC
                  </div>
                </article>
              ))
            )}
          </section>
        </div>

        <Modal open={vitalOpen} title="Record Vitals" onClose={() => setVitalOpen(false)}>
          <form onSubmit={handleRecordVitals} className="stack">
            <div className="grid-2">
              <div className="field"><label htmlFor="v-hr">Heart Rate (bpm)</label><input id="v-hr" type="number" className="input" value={hr} onChange={(e) => setHr(Number(e.target.value))} required /></div>
              <div className="field"><label htmlFor="v-spo2">SpO2 (%)</label><input id="v-spo2" type="number" className="input" value={spo2} onChange={(e) => setSpo2(Number(e.target.value))} required /></div>
              <div className="field"><label htmlFor="v-sbp">Systolic BP</label><input id="v-sbp" type="number" className="input" value={sbp} onChange={(e) => setSbp(Number(e.target.value))} required /></div>
              <div className="field"><label htmlFor="v-dbp">Diastolic BP</label><input id="v-dbp" type="number" className="input" value={dbp} onChange={(e) => setDbp(Number(e.target.value))} required /></div>
              <div className="field"><label htmlFor="v-temp">Temperature (°C)</label><input id="v-temp" type="number" step="0.1" className="input" value={temp} onChange={(e) => setTemp(Number(e.target.value))} required /></div>
              <div className="field"><label htmlFor="v-rr">Respiratory Rate</label><input id="v-rr" type="number" className="input" value={rr} onChange={(e) => setRr(Number(e.target.value))} required /></div>
            </div>
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button type="button" className="btn btn-secondary" onClick={() => setVitalOpen(false)}>Cancel</button>
              <button type="submit" className="btn btn-primary">Save Vitals</button>
            </div>
          </form>
        </Modal>

        <Modal open={noteOpen} title="Add Clinical Note" onClose={() => setNoteOpen(false)}>
          <form onSubmit={handleAddNote} className="stack">
            <div className="field">
              <label htmlFor="n-type">Note type</label>
              <select id="n-type" className="select" value={noteType} onChange={(e) => setNoteType(e.target.value as typeof noteType)}>
                <option value="soap">SOAP</option>
                <option value="progress">Progress</option>
                <option value="triage">Triage</option>
                <option value="discharge">Discharge</option>
              </select>
            </div>
            <div className="field">
              <label htmlFor="n-summary">Summary</label>
              <input id="n-summary" className="input" value={noteSummary} onChange={(e) => setNoteSummary(e.target.value)} required />
            </div>
            <div className="field">
              <label htmlFor="n-content">Clinical narrative</label>
              <textarea id="n-content" className="textarea" value={noteContent} onChange={(e) => setNoteContent(e.target.value)} required />
            </div>
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button type="button" className="btn btn-secondary" onClick={() => setNoteOpen(false)}>Cancel</button>
              <button type="submit" className="btn btn-primary">Save Note</button>
            </div>
          </form>
        </Modal>
      </div>
    );
  }

  return (
    <div className="stack" style={{ gap: 20 }}>
      <header className="page-header">
        <div>
          <h1>Patients &amp; EHR Charts</h1>
          <p>Search demographics, vitals trends, allergies, active medications, and notes.</p>
        </div>
        <div className="header-actions">
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => downloadAuthenticatedCsv("/api/exports/patients.csv", "medico-patients.csv")}
          >
            <Download size={15} aria-hidden="true" /> Export CSV
          </button>
          {canEditClinical && (
            <button type="button" className="btn btn-primary" onClick={() => setCreateOpen(true)}>
              <Plus size={15} aria-hidden="true" /> Register Patient
            </button>
          )}
        </div>
      </header>

      <div className="row" style={{ maxWidth: 420, position: "relative" }}>
        <label htmlFor="patient-search" className="sr-only">Search patients</label>
        <Search size={16} aria-hidden="true" style={{ position: "absolute", left: 12, color: "var(--text-muted)" }} />
        <input
          id="patient-search"
          className="input"
          style={{ paddingLeft: 36 }}
          placeholder="Search by name, MRN, or email..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </div>

      {patients.length === 0 ? (
        <div className="surface">
          <EmptyState
            title="No patients found"
            description="Try a different search query or register a new patient chart."
            action={
              canEditClinical ? (
                <button type="button" className="btn btn-primary" onClick={() => setCreateOpen(true)}>
                  Register patient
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
                <th>MRN</th>
                <th>Patient</th>
                <th>DOB / Sex</th>
                <th>Blood</th>
                <th>Allergies</th>
                <th>Active Rx</th>
                <th>Status</th>
                <th>Chart</th>
              </tr>
            </thead>
            <tbody>
              {patients.map((p) => (
                <tr key={p.id}>
                  <td className="mono tabular">{p.mrn}</td>
                  <td>
                    <strong>{p.full_name}</strong>
                    <div className="muted" style={{ fontSize: "0.78rem" }}>{p.email || p.phone}</div>
                  </td>
                  <td className="tabular">{p.date_of_birth} · {p.sex}</td>
                  <td className="mono">{p.blood_type}</td>
                  <td className="tabular">{p.allergy_count ?? 0}</td>
                  <td className="tabular">{p.active_rx_count ?? 0}</td>
                  <td><StatusBadge value={p.status} /></td>
                  <td>
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => setSelectedId(p.id)}>
                      Open Chart
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Modal open={createOpen} title="Register New Patient" onClose={() => setCreateOpen(false)}>
        <form onSubmit={handleCreatePatient} className="stack">
          <div className="field"><label htmlFor="p-name">Full name</label><input id="p-name" className="input" value={newName} onChange={(e) => setNewName(e.target.value)} required /></div>
          <div className="grid-2">
            <div className="field"><label htmlFor="p-dob">Date of birth</label><input id="p-dob" type="date" className="input" value={newDob} onChange={(e) => setNewDob(e.target.value)} required /></div>
            <div className="field"><label htmlFor="p-sex">Sex</label><select id="p-sex" className="select" value={newSex} onChange={(e) => setNewSex(e.target.value as typeof newSex)}><option value="female">Female</option><option value="male">Male</option><option value="other">Other</option></select></div>
          </div>
          <div className="grid-2">
            <div className="field"><label htmlFor="p-blood">Blood type</label><input id="p-blood" className="input" value={newBlood} onChange={(e) => setNewBlood(e.target.value)} /></div>
            <div className="field"><label htmlFor="p-phone">Phone</label><input id="p-phone" className="input" value={newPhone} onChange={(e) => setNewPhone(e.target.value)} /></div>
          </div>
          <div className="field"><label htmlFor="p-email">Email</label><input id="p-email" type="email" className="input" value={newEmail} onChange={(e) => setNewEmail(e.target.value)} /></div>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setCreateOpen(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary">Create Chart</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
