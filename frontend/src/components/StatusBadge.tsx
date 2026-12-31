interface StatusBadgeProps {
  value: string;
  tone?: "neutral" | "accent" | "success" | "warning" | "danger" | "info";
}

export function StatusBadge({ value, tone }: StatusBadgeProps) {
  const norm = value.toLowerCase();
  const resolved =
    tone ??
    (norm === "completed" || norm === "active" || norm === "resolved" || norm === "valid"
      ? "success"
      : norm === "in_progress" || norm === "in_care" || norm === "checked_in"
      ? "info"
      : norm === "escalated" || norm === "severe" || norm === "contraindicated" || norm === "high"
      ? "danger"
      : norm === "waiting" || norm === "moderate" || norm === "cancelled"
      ? "warning"
      : "neutral");

  return (
    <span className={`badge badge-${resolved}`}>
      {value.replaceAll("_", " ")}
    </span>
  );
}

export function AcuityBadge({ level, label }: { level: number; label: string }) {
  const tone =
    level === 1
      ? "danger"
      : level === 2
      ? "danger"
      : level === 3
      ? "warning"
      : level === 4
      ? "info"
      : "neutral";
  return (
    <span className={`badge badge-${tone} tabular`}>
      ESI-{level} · {label}
    </span>
  );
}
