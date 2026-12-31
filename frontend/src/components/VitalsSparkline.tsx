interface VitalsSparklineProps {
  label: string;
  unit: string;
  values: number[];
  stroke?: string;
}

export function VitalsSparkline({
  label,
  unit,
  values,
  stroke = "#0F6B66",
}: VitalsSparklineProps) {
  if (values.length === 0) {
    return (
      <div className="kpi-card">
        <span className="kpi-label">{label}</span>
        <span className="muted" style={{ fontSize: "0.85rem" }}>
          No readings
        </span>
      </div>
    );
  }

  const latest = values[values.length - 1];
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const w = 180;
  const h = 44;
  const pad = 4;

  const points = values.map((val, idx) => {
    const x =
      values.length === 1
        ? w / 2
        : pad + (idx / (values.length - 1)) * (w - pad * 2);
    const y = h - pad - ((val - min) / span) * (h - pad * 2);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });

  return (
    <div className="kpi-card">
      <div className="row" style={{ justifyContent: "space-between", gap: 4 }}>
        <span className="kpi-label">{label}</span>
        <span className="mono tabular" style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
          {min}–{max}
        </span>
      </div>
      <div className="kpi-value" style={{ fontSize: "1.45rem" }}>
        {latest}{" "}
        <span style={{ fontSize: "0.82rem", fontWeight: 500, color: "var(--text-muted)" }}>
          {unit}
        </span>
      </div>
      <svg
        width="100%"
        height={h}
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-label={`${label} trend from ${values[0]} to ${latest} ${unit}`}
      >
        <polyline
          fill="none"
          stroke={stroke}
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          points={points.join(" ")}
        />
        {values.map((val, idx) => {
          const [cx, cy] = points[idx].split(",");
          return (
            <circle key={idx} cx={cx} cy={cy} r={idx === values.length - 1 ? 3.5 : 2.2} fill={stroke}>
              <title>{`${val} ${unit}`}</title>
            </circle>
          );
        })}
      </svg>
    </div>
  );
}
