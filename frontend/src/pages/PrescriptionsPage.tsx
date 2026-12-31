import { useCallback, useEffect, useState, type FormEvent } from "react";
import { AlertTriangle, Plus, Printer } from "lucide-react";
import { apiFetch } from "../api/client";
import { Modal } from "../components/Modal";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { Patient, Prescription, SafetyWarning } from "../types";

export function PrescriptionsPage() {
  const { user } = useAuth();
  const { notify } = useToast();
  const canPrescribe = user?.role === "admin" || user?.role === "doctor";
  const [items, setItems] = useState<Prescription[]>([]);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [modalOpen, setModalOpen] = useState(false);

  const [patientId, setPatientId] = useState("");
  const [medication, setMedication] = useState("");
  const [dosage, setDosage] = useState("500 mg");
  const [frequency, setFrequency] = useState("Once daily");
  const [refills, setRefills] = useState(1);
  const [instructions, setInstructions] = useState("");
  const [warnings, setWarnings] = useState<SafetyWarning[] | null>(null);

  const load = useCallback(() => {
    Promise.all([
      apiFetch<Prescription[]>("/api/prescriptions"),
      apiFetch<Patient[]>("/api/patients"),
    ])
      .then(([rx, pats]) => {
        setItems(rx);
        setPatients(pats);
        if (!patientId && pats[0]) setPatientId(pats[0].id);
      })
      .catch((err) => notify(err.message, "error"));
  }, [notify, patientId]);

  useEffect(() => {
    load();
  }, [load]);

  async function runSafetyCheck() {
    if (!patientId || !medication.trim()) return;
    try {
      const res = await apiFetch<{ warnings: SafetyWarning[] }>(
        "/api/prescriptions/check-interactions",
        {
          method: "POST",
          body: JSON.stringify({ patient_id: patientId, medication }),
        }
      );
      setWarnings(res.warnings);
    } catch (err) {
      notify(err instanceof Error ? err.message : "Safety check failed.", "error");
    }
  }

  async function handleCreate(e: FormEvent) {
    e.preventDefault();
    try {
      await apiFetch("/api/prescriptions", {
        method: "POST",
        body: JSON.stringify({
          patient_id: patientId,
          medication,
          dosage,
          frequency,
          refills_remaining: Number(refills),
          instructions,
        }),
      });
      notify("Prescription recorded.", "success");
      setModalOpen(false);
      setMedication("");
      setInstructions("");
      setWarnings(null);
      load();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Could not issue prescription.", "error");
    }
  }

  async function handleRefill(id: string) {
    try {
      await apiFetch(`/api/prescriptions/${id}/refill`, { method: "POST" });
      notify("Refill processed.", "success");
      load();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Refill unavailable.", "error");
    }
  }

  return (
    <div className="stack" style={{ gap: 20 }}>
      <header className="page-header">
        <div>
          <h1>Prescriptions &amp; Safety Checks</h1>
          <p>Real-time allergy cross-reactivity and pairwise drug-interaction screening.</p>
        </div>
        <div className="header-actions no-print">
          <button type="button" className="btn btn-secondary" onClick={() => window.print()}>
            <Printer size={15} aria-hidden="true" /> Print Summary
          </button>
          {canPrescribe && (
            <button type="button" className="btn btn-primary" onClick={() => { setWarnings(null); setModalOpen(true); }}>
              <Plus size={15} aria-hidden="true" /> Issue Prescription
            </button>
          )}
        </div>
      </header>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Medication</th>
              <th>Patient</th>
              <th>Regimen</th>
              <th>Refills</th>
              <th>Safety Warnings</th>
              <th>Status</th>
              <th className="no-print">Action</th>
            </tr>
          </thead>
          <tbody>
            {items.map((rx) => (
              <tr key={rx.id}>
                <td>
                  <strong>{rx.medication}</strong>
                  <div className="muted" style={{ fontSize: "0.78rem" }}>{rx.prescriber_name ?? "Physician"}</div>
                </td>
                <td>
                  {rx.patient_name}
                  <div className="mono muted" style={{ fontSize: "0.75rem" }}>{rx.patient_mrn}</div>
                </td>
                <td>
                  {rx.dosage} · {rx.frequency}
                  <div className="muted" style={{ fontSize: "0.78rem" }}>{rx.instructions || rx.route}</div>
                </td>
                <td className="tabular">{rx.refills_remaining}</td>
                <td>
                  {rx.warnings.length === 0 ? (
                    <span className="badge badge-success">Clear</span>
                  ) : (
                    <div className="stack" style={{ gap: 4 }}>
                      {rx.warnings.map((w, i) => (
                        <span key={i} className="badge badge-danger">
                          <AlertTriangle size={12} aria-hidden="true" /> {w.severity}: {w.related_to}
                        </span>
                      ))}
                    </div>
                  )}
                </td>
                <td><StatusBadge value={rx.status} /></td>
                <td className="no-print">
                  {rx.status === "active" && rx.refills_remaining > 0 && (
                    <button type="button" className="btn btn-secondary btn-sm" onClick={() => handleRefill(rx.id)}>
                      Refill
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Modal open={modalOpen} title="Issue New Prescription" onClose={() => setModalOpen(false)}>
        <form onSubmit={handleCreate} className="stack">
          <div className="field">
            <label htmlFor="rx-patient">Patient</label>
            <select id="rx-patient" className="select" value={patientId} onChange={(e) => { setPatientId(e.target.value); setWarnings(null); }}>
              {patients.map((p) => (
                <option key={p.id} value={p.id}>{p.full_name} ({p.mrn})</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="rx-med">Medication</label>
            <div className="row">
              <input id="rx-med" className="input" style={{ flex: 1 }} value={medication} onChange={(e) => setMedication(e.target.value)} placeholder="e.g. Amoxicillin, Aspirin, Ibuprofen" required />
              <button type="button" className="btn btn-secondary" onClick={runSafetyCheck}>
                Check Safety
              </button>
            </div>
          </div>

          {warnings !== null && (
            warnings.length === 0 ? (
              <div className="alert alert-success">No allergies or pairwise drug interactions detected.</div>
            ) : (
              <div className="alert alert-danger" role="alert">
                <strong>{warnings.length} safety alert(s) detected:</strong>
                <ul style={{ margin: "4px 0 0", paddingLeft: 18 }}>
                  {warnings.map((w, idx) => (
                    <li key={idx}>
                      <strong>{w.severity.toUpperCase()}:</strong> {w.message}
                    </li>
                  ))}
                </ul>
              </div>
            )
          )}

          <div className="grid-3">
            <div className="field"><label htmlFor="rx-dose">Dosage</label><input id="rx-dose" className="input" value={dosage} onChange={(e) => setDosage(e.target.value)} required /></div>
            <div className="field"><label htmlFor="rx-freq">Frequency</label><input id="rx-freq" className="input" value={frequency} onChange={(e) => setFrequency(e.target.value)} required /></div>
            <div className="field"><label htmlFor="rx-refills">Refills</label><input id="rx-refills" type="number" min={0} max={12} className="input" value={refills} onChange={(e) => setRefills(Number(e.target.value))} /></div>
          </div>
          <div className="field"><label htmlFor="rx-inst">Instructions</label><textarea id="rx-inst" className="textarea" value={instructions} onChange={(e) => setInstructions(e.target.value)} /></div>
          <div className="row" style={{ justifyContent: "flex-end" }}>
            <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>Cancel</button>
            <button type="submit" className="btn btn-primary">Issue Prescription</button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
