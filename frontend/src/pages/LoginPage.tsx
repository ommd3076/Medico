import { useState, type FormEvent } from "react";
import { ClipboardList, ShieldCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import type { Role } from "../types";

const DEMO_ACCOUNTS: { label: string; email: string; role: string }[] = [
  { label: "Dr. Arjun Sharma", email: "dr.sharma@medico.local", role: "Doctor · Cardiology" },
  { label: "Dr. Maya Nair", email: "admin@medico.local", role: "Admin · Director" },
  { label: "Meera Kulkarni", email: "nurse.meera@medico.local", role: "Nurse · Triage Lead" },
  { label: "Rohan Verma", email: "patient@medico.local", role: "Patient portal" },
];

export function LoginPage() {
  const { login, register } = useAuth();
  const { notify } = useToast();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("dr.sharma@medico.local");
  const [password, setPassword] = useState("medico123");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState<Role>("patient");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(email, password);
        notify("Signed in to Medico.", "success");
      } else {
        await register({ email, password, full_name: fullName, role });
        notify("Account created.", "success");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="login-shell">
      <section className="login-aside" aria-label="Medico product summary">
        <div className="row">
          <div className="brand-mark" aria-hidden="true">
            <ClipboardList size={18} />
          </div>
          <span className="brand-name" style={{ color: "var(--text-inverse)", fontSize: "1.3rem" }}>
            Medico
          </span>
        </div>

        <div className="stack" style={{ gap: 16, maxWidth: 460 }}>
          <h1>Calm, structured clinical operations for modern care teams.</h1>
          <p style={{ color: "rgba(247,246,242,0.78)", fontSize: "0.98rem" }}>
            Unify patient charts, deterministic ESI-5 symptom triage, conflict-checked scheduling,
            drug-interaction safety alerts, and SHA-256 hash-chained audit logs in one workspace.
          </p>
        </div>

        <div className="row" style={{ color: "rgba(247,246,242,0.72)", fontSize: "0.84rem" }}>
          <ShieldCheck size={16} aria-hidden="true" />
          <span>PBKDF2-SHA256 authentication · Role-based access · Tamper-evident audit chain</span>
        </div>
      </section>

      <main className="login-panel">
        <div className="login-card stack">
          <div>
            <h2>{mode === "login" ? "Sign in to Medico" : "Create an account"}</h2>
            <p className="muted" style={{ fontSize: "0.86rem", marginTop: 4 }}>
              {mode === "login"
                ? "Enter your clinic credentials or pick a demo role below."
                : "Register a local workspace account."}
            </p>
          </div>

          {error && (
            <div className="alert alert-danger" role="alert">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="stack">
            {mode === "register" && (
              <>
                <div className="field">
                  <label htmlFor="full-name">Full name</label>
                  <input
                    id="full-name"
                    className="input"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Dr. Ananya Sen"
                  />
                </div>
                <div className="field">
                  <label htmlFor="reg-role">Role</label>
                  <select
                    id="reg-role"
                    className="select"
                    value={role}
                    onChange={(e) => setRole(e.target.value as Role)}
                  >
                    <option value="patient">Patient</option>
                    <option value="nurse">Nurse</option>
                    <option value="doctor">Doctor</option>
                    <option value="admin">Admin</option>
                  </select>
                </div>
              </>
            )}

            <div className="field">
              <label htmlFor="email">Email address</label>
              <input
                id="email"
                type="email"
                className="input"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>

            <div className="field">
              <label htmlFor="password">Password</label>
              <input
                id="password"
                type="password"
                className="input"
                autoComplete={mode === "login" ? "current-password" : "new-password"}
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={submitting}
            >
              {submitting
                ? "Please wait..."
                : mode === "login"
                ? "Sign in"
                : "Create account"}
            </button>
          </form>

          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => {
              setError("");
              setMode(mode === "login" ? "register" : "login");
            }}
          >
            {mode === "login"
              ? "Need an account? Register"
              : "Already have an account? Sign in"}
          </button>

          {mode === "login" && (
            <div className="stack" style={{ gap: 8, paddingTop: 8, borderTop: "1px solid var(--border-subtle)" }}>
              <span className="muted" style={{ fontSize: "0.78rem" }}>
                Quick demo credentials (password: <code className="mono">medico123</code>)
              </span>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6 }}>
                {DEMO_ACCOUNTS.map((acct) => (
                  <button
                    key={acct.email}
                    type="button"
                    className="btn btn-secondary btn-sm"
                    style={{ flexDirection: "column", alignItems: "flex-start", gap: 1, padding: "7px 10px" }}
                    onClick={() => {
                      setEmail(acct.email);
                      setPassword("medico123");
                    }}
                  >
                    <span style={{ fontWeight: 600, fontSize: "0.8rem" }}>{acct.label}</span>
                    <span className="muted" style={{ fontSize: "0.71rem" }}>{acct.role}</span>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
