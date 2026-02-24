export default function KpiCard({ label, value }) {
  return (
    <div className="kpi-card">
      <p className="kpi-label">{label}</p>
      <h3>{value}</h3>
    </div>
  );
}
