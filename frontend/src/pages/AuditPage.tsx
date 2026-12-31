import { useCallback, useEffect, useState } from "react";
import { Download, ShieldCheck } from "lucide-react";
import { apiFetch, downloadAuthenticatedCsv } from "../api/client";
import { useToast } from "../context/ToastContext";
import type { AuditEntry, AuditVerifyResult } from "../types";

export function AuditPage() {
  const { notify } = useToast();
  const [entries, setEntries] = useState<AuditEntry[]>([]);
  const [filter, setFilter] = useState("");
  const [verifyResult, setVerifyResult] = useState<AuditVerifyResult | null>(null);

  const load = useCallback(() => {
    const qs = filter.trim() ? `?action=${encodeURIComponent(filter.trim())}` : "";
    apiFetch<AuditEntry[]>(`/api/audit${qs}`)
      .then(setEntries)
      .catch((err) => notify(err.message, "error"));
  }, [filter, notify]);

  useEffect(() => {
    load();
  }, [load]);

  async function verifyChain() {
    try {
      const result = await apiFetch<AuditVerifyResult>("/api/audit/verify");
      setVerifyResult(result);
      notify(
        result.valid
          ? `Audit chain intact (${result.checked} records verified).`
          : `Integrity failure detected at seq ${result.broken_at_seq}!`,
        result.valid ? "success" : "error"
      );
    } catch (err) {
      notify(err instanceof Error ? err.message : "Verification failed.", "error");
    }
  }

  return (
    <div className="stack" style={{ gap: 20 }}>
      <header className="page-header">
        <div>
          <h1>Tamper-Evident Audit Log</h1>
          <p>SHA-256 hash-chained ledger recording every clinical read/write workflow.</p>
        </div>
        <div className="header-actions">
          <button type="button" className="btn btn-secondary" onClick={() => downloadAuthenticatedCsv("/api/exports/audit.csv", "medico-audit.csv")}>
            <Download size={15} aria-hidden="true" /> Export CSV
          </button>
          <button type="button" className="btn btn-primary" onClick={verifyChain}>
            <ShieldCheck size={15} aria-hidden="true" /> Verify Hash Chain
          </button>
        </div>
      </header>

      {verifyResult && (
        <div className={`alert ${verifyResult.valid ? "alert-success" : "alert-danger"}`} role="status">
          <strong>
            {verifyResult.valid
              ? `Chain verified — ${verifyResult.checked} / ${verifyResult.total} entries valid`
              : `Tampering detected at sequence #${verifyResult.broken_at_seq}: ${verifyResult.reason}`}
          </strong>
          {verifyResult.head_hash && (
            <span className="mono" style={{ fontSize: "0.78rem", wordBreak: "break-all" }}>
              Head SHA-256: {verifyResult.head_hash}
            </span>
          )}
        </div>
      )}

      <div className="row" style={{ maxWidth: 340 }}>
        <label htmlFor="audit-filter" className="sr-only">Filter by action</label>
        <input
          id="audit-filter"
          className="input"
          placeholder="Filter action (e.g. patient., triage.)"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        />
      </div>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Seq</th>
              <th>Action</th>
              <th>Actor</th>
              <th>Entity</th>
              <th>Chain Hash</th>
              <th>Timestamp (UTC)</th>
            </tr>
          </thead>
          <tbody>
            {entries.map((entry) => (
              <tr key={entry.id}>
                <td className="mono tabular">#{entry.seq}</td>
                <td><span className="mono" style={{ fontSize: "0.82rem" }}>{entry.action}</span></td>
                <td>
                  <div>{entry.actor_email}</div>
                  <div className="muted" style={{ fontSize: "0.75rem", textTransform: "capitalize" }}>{entry.actor_role}</div>
                </td>
                <td className="mono" style={{ fontSize: "0.8rem" }}>{entry.entity_type} · {entry.entity_id}</td>
                <td className="mono muted" style={{ fontSize: "0.76rem" }} title={entry.entry_hash}>
                  {entry.entry_hash.slice(0, 14)}…
                </td>
                <td className="mono tabular" style={{ fontSize: "0.78rem" }}>
                  {new Date(entry.created_at).toISOString().slice(0, 19).replace("T", " ")}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
