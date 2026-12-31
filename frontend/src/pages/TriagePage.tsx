import { useCallback, useEffect, useState, type FormEvent } from "react";
import { apiFetch } from "../api/client";
import { AcuityBadge, StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { Patient, TriageRecord } from "../types";

const RED_FLAG_OPTIONS = [
  { id: "airway_compromise", label: "Airway compromise" },
  { id: "severe_bleeding", label: "Severe bleeding" },
  { id: "chest_pain", label: "Acute chest pain" },
  { id: "stroke_signs", label: "Stroke / focal deficit" },
  { id: "severe_dyspnea", label: "Severe dyspnea" },
  { id: "anaphylaxis", label: "Suspected anaphylaxis" },
  { id: "sepsis_concern", label: "Sepsis concern" },
  { id: "altered_mental_status", label: "Altered mental status" },
];

interface TriagePreview {
  acuity_level: number;
  priority_label: string;
  recommended_wait_minutes: number;
  rationale: string[];
}

export function TriagePage() {
  const { canEditClinical } = useAuth();
  const { notify } = useToast();
  const [queue, setQueue] = useState<TriageRecord[]>([]);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [patientId, setPatientId] = useState("");
  const [complaint, setComplaint] = useState("");
  const [hr, setHr] = useState(96);
  const [sbp, setSbp] = useState(124);
  const [dbp, setDbp] = useState(80);
  const [temp, setTemp] = useState(37.2);
  const [spo2, setSpo2] = useState(97);
  const [rr, setRr] = useState(18);
  const [pain, setPain] = useState(4);
  const [flags, setFlags] = useState<string[]>([]);
  const [preview, setPreview] = useState<TriagePreview | null>(null);

  const load = useCallback(() => {
    Promise.all([
      apiFetch<TriageRecord[]>("/api/triage"),
      apiFetch<Patient[]>("/api/patients"),
    ])
      .then(([q, p]) => {
        setQueue(q);
        setPatients(p);
        if (!patientId && p[0]) setPatientId(p[0].id);
      })
      .catch((err) => notify(err.message, "error"));
  }, [notify, patientId]);

  useEffect(() => {
    load();
  }, [load]);

  function toggleFlag(id: string) {
    setFlags((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  }

  async function runPreview() {
    try {
      const result = await apiFetch<TriagePreview>("/api/triage/preview", {
        method: "POST",
        body: JSON.stringify({
          heart_rate_bpm: Number(hr),
          systolic_bp: Number(sbp),
          diastolic_bp: Number(dbp),
          temperature_c: Number(temp),
          spo2_pct: Number(spo2),
          respiratory_rate: Number(rr),
          pain_score: Number(pain),
          red_flags: flags,
        }),
      });
      setPreview(result);
    } catch (err) {
      notify(err instanceof Error ? err.message : "Preview failed.", "error");
    }
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    try {
      await apiFetch("/api/triage", {
        method: "POST",
        body: JSON.stringify({
          patient_id: patientId,
          chief_complaint: complaint,
          heart_rate_bpm: Number(hr),
          systolic_bp: Number(sbp),
          diastolic_bp: Number(dbp),
          temperature_c: Number(temp),
          spo2_pct: Number(spo2),
          respiratory_rate: Number(rr),
          pain_score: Number(pain),
          red_flags: flags,
        }),
      });
      notify("Triage assessment queued.", "success");
      setComplaint("");
      setFlags([]);
      setPreview(null);
      load();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Submission failed.", "error");
    }
  }

  async function updateStatus(id: string, status: string) {
    try {
      await apiFetch(`/api/triage/${id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      notify(`Triage marked ${status.replaceAll("_", " ")}.`, "success");
      load();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Update failed.", "error");
    }
  }

  return (
    <div className="stack" style={{ gap: 20 }}>
      <header className="page-header">
        <div>
          <h1>Symptom Triage Queue</h1>
          <p>Deterministic ESI-5 acuity scoring ordered by urgency and wait threshold.</p>
        </div>
      </header>

      <div className="grid-2" style={{ alignItems: "start" }}>
        <section className="surface stack">
          <h2>Active Triage Queue</h2>
          {queue.map((item) => (
            <div
              key={item.id}
              style={{
                border: "1px solid var(--border-subtle)",
                borderRadius: "var(--radius-sm)",
                padding: 14,
                display: "flex",
                flexDirection: "column",
                gap: 8,
              }}
            >
              <div className="row" style={{ justifyContent: "space-between" }}>
                <div>
                  <strong>{item.patient_name}</strong>{" "}
                  <span className="mono muted" style={{ fontSize: "0.78rem" }}>{item.patient_mrn}</span>
                </div>
                <AcuityBadge level={item.acuity_level} label={item.priority_label} />
              </div>
              <p className="secondary" style={{ fontSize: "0.88rem" }}>{item.chief_complaint}</p>
              <div className="mono tabular muted" style={{ fontSize: "0.78rem" }}>
                HR {item.heart_rate_bpm} · BP {item.systolic_bp}/{item.diastolic_bp} · SpO2 {item.spo2_pct}% · Temp {item.temperature_c}°C · Pain {item.pain_score}/10
              </div>
              <ul style={{ margin: 0, paddingLeft: 18, fontSize: "0.82rem", color: "var(--text-secondary)" }}>
                {item.rationale.map((line, idx) => (
                  <li key={idx}>{line}</li>
                ))}
              </ul>
              <div className="row" style={{ justifyContent: "space-between", paddingTop: 4 }}>
                <StatusBadge value={item.status} />
                {canEditClinical && (
                  <div className="row" style={{ gap: 6 }}>
                    {item.status !== "in_care" && (
                      <button type="button" className="btn btn-secondary btn-sm" onClick={() => updateStatus(item.id, "in_care")}>
                        Move to Care
                      </button>
                    )}
                    <button type="button" className="btn btn-primary btn-sm" onClick={() => updateStatus(item.id, "resolved")}>
                      Resolve
                    </button>
                  </div>
                )}
              </div>
            </div>
          ))}
        </section>

        {canEditClinical && (
          <section className="surface stack">
            <h2>ESI-5 Intake Scorer</h2>
            <form onSubmit={handleSubmit} className="stack">
              <div className="field">
                <label htmlFor="t-patient">Patient</label>
                <select id="t-patient" className="select" value={patientId} onChange={(e) => setPatientId(e.target.value)} required>
                  {patients.map((p) => (
                    <option key={p.id} value={p.id}>{p.full_name} ({p.mrn})</option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label htmlFor="t-complaint">Chief complaint</label>
                <input id="t-complaint" className="input" value={complaint} onChange={(e) => setComplaint(e.target.value)} placeholder="Describe presenting symptoms" required />
              </div>
              <div className="grid-3">
                <div className="field"><label htmlFor="t-hr">HR (bpm)</label><input id="t-hr" type="number" className="input" value={hr} onChange={(e) => setHr(Number(e.target.value))} /></div>
                <div className="field"><label htmlFor="t-spo2">SpO2 (%)</label><input id="t-spo2" type="number" className="input" value={spo2} onChange={(e) => setSpo2(Number(e.target.value))} /></div>
                <div className="field"><label htmlFor="t-rr">RR (/min)</label><input id="t-rr" type="number" className="input" value={rr} onChange={(e) => setRr(Number(e.target.value))} /></div>
                <div className="field"><label htmlFor="t-sbp">Systolic</label><input id="t-sbp" type="number" className="input" value={sbp} onChange={(e) => setSbp(Number(e.target.value))} /></div>
                <div className="field"><label htmlFor="t-dbp">Diastolic</label><input id="t-dbp" type="number" className="input" value={dbp} onChange={(e) => setDbp(Number(e.target.value))} /></div>
                <div className="field"><label htmlFor="t-temp">Temp (°C)</label><input id="t-temp" type="number" step="0.1" className="input" value={temp} onChange={(e) => setTemp(Number(e.target.value))} /></div>
              </div>
              <div className="field">
                <label htmlFor="t-pain">Pain score: <span className="tabular">{pain}/10</span></label>
                <input id="t-pain" type="range" min={0} max={10} value={pain} onChange={(e) => setPain(Number(e.target.value))} />
              </div>
              <fieldset style={{ border: 0, padding: 0, margin: 0 }}>
                <legend style={{ fontSize: "0.82rem", fontWeight: 500, color: "var(--text-secondary)", marginBottom: 6 }}>
                  Red-flag symptoms
                </legend>
                <div className="checkbox-grid">
                  {RED_FLAG_OPTIONS.map((opt) => (
                    <label key={opt.id} className="checkbox-item">
                      <input type="checkbox" checked={flags.includes(opt.id)} onChange={() => toggleFlag(opt.id)} />
                      <span>{opt.label}</span>
                    </label>
                  ))}
                </div>
              </fieldset>

              {preview && (
                <div className={`alert ${preview.acuity_level <= 2 ? "alert-danger" : preview.acuity_level === 3 ? "alert-warning" : "alert-success"}`}>
                  <strong>
                    Recommended: ESI-{preview.acuity_level} ({preview.priority_label}) — target wait {preview.recommended_wait_minutes} min
                  </strong>
                  <span>{preview.rationale.join(" ")}</span>
                </div>
              )}

              <div className="row" style={{ justifyContent: "flex-end" }}>
                <button type="button" className="btn btn-secondary" onClick={runPreview}>
                  Preview Acuity
                </button>
                <button type="submit" className="btn btn-primary">
                  Queue Assessment
                </button>
              </div>
            </form>
          </section>
        )}
      </div>
    </div>
  );
}
