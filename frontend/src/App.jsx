import { useMemo, useState } from 'react';
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import KpiCard from './components/KpiCard';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export default function App() {
  const [files, setFiles] = useState({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  const kpis = useMemo(() => {
    if (!result) return [];
    return [
      { label: 'Baseline mean sales', value: `$${result.forecast.baseline_mean_sales.toLocaleString()}` },
      { label: 'Predicted churn rate', value: `${(result.churn.churn_rate * 100).toFixed(1)}%` },
      {
        label: 'Best revenue uplift',
        value: `${result.optimization[0]?.projected_revenue_delta_pct?.toFixed(2) ?? '0.00'}%`
      }
    ];
  }, [result]);

  const onFileChange = (event) => {
    const { name, files: selected } = event.target;
    setFiles((prev) => ({ ...prev, [name]: selected?.[0] }));
  };

  const analyze = async () => {
    if (!files.sales_csv || !files.customer_csv || !files.marketing_csv) {
      setError('Please upload all required CSV files.');
      return;
    }

    setLoading(true);
    setError('');

    const formData = new FormData();
    formData.append('sales_csv', files.sales_csv);
    formData.append('customer_csv', files.customer_csv);
    formData.append('marketing_csv', files.marketing_csv);

    try {
      const response = await fetch(`${API_URL}/analyze`, { method: 'POST', body: formData });
      if (!response.ok) {
        const details = await response.json();
        throw new Error(details.detail || 'Failed to analyze datasets.');
      }
      const payload = await response.json();
      setResult(payload);
    } catch (apiError) {
      setError(apiError.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="page">
      <header>
        <h1>AI Business Decision Intelligence Platform</h1>
        <p>Upload your data to get forecasts, churn insights, and revenue optimization actions.</p>
      </header>

      <section className="upload-panel">
        <label>
          Sales CSV
          <input type="file" accept=".csv" name="sales_csv" onChange={onFileChange} />
        </label>
        <label>
          Customer CSV
          <input type="file" accept=".csv" name="customer_csv" onChange={onFileChange} />
        </label>
        <label>
          Marketing CSV
          <input type="file" accept=".csv" name="marketing_csv" onChange={onFileChange} />
        </label>
        <button onClick={analyze} disabled={loading}>
          {loading ? 'Analyzing...' : 'Run Intelligence'}
        </button>
      </section>

      {error && <p className="error">{error}</p>}

      {result && (
        <>
          <section className="kpi-grid">
            {kpis.map((kpi) => (
              <KpiCard key={kpi.label} {...kpi} />
            ))}
          </section>

          <section className="chart-card">
            <h2>Sales Forecast</h2>
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={result.forecast.forecast}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="period" />
                <YAxis />
                <Tooltip />
                <Line dataKey="predicted_sales" stroke="#2563eb" strokeWidth={3} />
              </LineChart>
            </ResponsiveContainer>
          </section>

          <section className="optimization-table">
            <h2>Revenue Optimization Scenarios</h2>
            <table>
              <thead>
                <tr>
                  <th>Price Δ</th>
                  <th>Marketing Δ</th>
                  <th>Projected Revenue Δ</th>
                  <th>Rationale</th>
                </tr>
              </thead>
              <tbody>
                {result.optimization.map((scenario, index) => (
                  <tr key={`${scenario.price_adjustment_pct}-${index}`}>
                    <td>{scenario.price_adjustment_pct}%</td>
                    <td>{scenario.marketing_adjustment_pct}%</td>
                    <td>{scenario.projected_revenue_delta_pct}%</td>
                    <td>{scenario.rationale}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </>
      )}
    </main>
  );
}
