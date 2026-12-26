import { useEffect, useState } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  LineChart, Line, CartesianGrid, Legend
} from 'recharts'

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export default function App() {
  const [summary, setSummary] = useState<any>(null)
  const [budget, setBudget] = useState<number>(30000)
  const [optResult, setOptResult] = useState<any>(null)
  const [timeVarying, setTimeVarying] = useState<boolean>(false)

  useEffect(() => {
    fetch(`${API}/api/emissions/summary`).then(r => r.json()).then(setSummary).catch(() => {})
  }, [])

  const runOptimise = async () => {
    const res = await fetch(`${API}/api/optimise`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        budget,
        baseline_electricity_tonnes: 100,
        has_time_varying_grid_intensity: timeVarying,
      }),
    })
    setOptResult(await res.json())
  }

  const scopeData = summary?.by_scope
    ? Object.entries(summary.by_scope).map(([name, kg]) => ({ name, kg }))
    : []

  return (
    <div style={{ fontFamily: 'system-ui, sans-serif', maxWidth: 1100, margin: '0 auto', padding: 24 }}>
      <h1>Intelligent Carbon Footprint Prediction &amp; Optimisation Engine</h1>
      <p style={{ color: '#555' }}>
        Deterministic emissions (<code>activity × factor</code>) · CEA v20.0 (India) · IPCC · UK DESNZ (non-Indian)
      </p>

      <section style={{ marginTop: 24, padding: 16, border: '1px solid #ddd', borderRadius: 8 }}>
        <h2>Emissions Summary</h2>
        {summary ? (
          <div>
            <p>
              <strong>Total:</strong> {summary.total_tonnes_co2e} tCO2e (±{(summary.uncertainty_kg_co2e / 1000).toFixed(3)} tCO2e)
            </p>
            <div style={{ width: '100%', height: 240 }}>
              <ResponsiveContainer>
                <BarChart data={scopeData}>
                  <XAxis dataKey="name" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="kg" fill="#16a34a" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        ) : (
          <p>No data loaded or backend offline.</p>
        )}
      </section>

      <section style={{ marginTop: 24, padding: 16, border: '1px solid #ddd', borderRadius: 8 }}>
        <h2>MILP Reduction Optimiser &amp; Trade-off Curve</h2>
        <div style={{ display: 'flex', gap: 16, alignItems: 'center', marginBottom: 16 }}>
          <label>
            Budget ($): <strong>{budget}</strong>
            <input
              type="range"
              min={0}
              max={80000}
              step={2500}
              value={budget}
              onChange={e => setBudget(Number(e.target.value))}
              style={{ marginLeft: 8 }}
            />
          </label>
          <label>
            <input
              type="checkbox"
              checked={timeVarying}
              onChange={e => setTimeVarying(e.target.checked)}
            />{' '}
            Time-varying grid intensity available
          </label>
          <button onClick={runOptimise} style={{ padding: '8px 16px', cursor: 'pointer' }}>
            Optimise
          </button>
        </div>

        {optResult && (
          <div>
            <p>
              <strong>Status:</strong> {optResult.status} | <strong>Cost:</strong> ${optResult.total_cost} |{' '}
              <strong>Avoided:</strong> {optResult.total_tonnes_avoided} tCO2e/yr |{' '}
              <strong>Cost/tonne:</strong> {optResult.cost_per_tonne_avoided ? `$${optResult.cost_per_tonne_avoided}` : 'N/A'}
            </p>
            <ul>
              {optResult.selected_actions.map((a: any) => (
                <li key={a.id}>
                  {a.name} — ${a.capex} ({a.tonnes_avoided} tCO2e/yr)
                </li>
              ))}
            </ul>
            <div style={{ width: '100%', height: 240 }}>
              <ResponsiveContainer>
                <LineChart data={optResult.trade_off_curve}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="budget" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="tonnes_avoided" stroke="#2563eb" name="tCO2e Avoided" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}
      </section>
    </div>
  )
}
