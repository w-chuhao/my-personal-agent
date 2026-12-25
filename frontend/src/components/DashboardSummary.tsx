import { useEffect, useState, type FormEvent } from 'react'
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../lib/api'
import { formatMoney, parseCents } from '../lib/format'
import type { FinanceSummary } from '../lib/types'

export default function DashboardSummary({ month, revision, onUpdated }: { month: string; revision: number; onUpdated: () => void }) {
  const [summary, setSummary] = useState<FinanceSummary | null>(null)
  const [error, setError] = useState('')
  const [budget, setBudget] = useState('')
  const [saving, setSaving] = useState(false)
  const [reload, setReload] = useState(0)
  useEffect(() => {
    let active = true
    api.request<FinanceSummary>(`/api/summary?month=${month}`).then(data => { if (active) { setSummary(data); setError('') } }).catch(() => { if (active) setError('Could not load your summary.') })
    return () => { active = false }
  }, [month, revision, reload])
  async function saveBudget(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const cents = parseCents(budget)
    if (cents === null) { setError('Enter a valid budget with up to two decimal places.'); return }
    setSaving(true); setError('')
    try {
      await api.request(`/api/budgets/${month}`, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ budget_cents: cents }) })
      setBudget(''); onUpdated()
    } catch { setError('Could not save your budget. Please try again.') } finally { setSaving(false) }
  }
  return <section className="dashboard" aria-labelledby="dashboard-title"><p className="eyebrow">The big picture · {month}</p><h2 id="dashboard-title">Your spending</h2>
    {error && <p role="alert" className="error">{error} {!summary && <button onClick={() => setReload(value => value + 1)}>Retry</button>}</p>}
    {!summary && !error && <p role="status">Loading summary...</p>}
    {summary && <><div className="card"><p className="eyebrow">Spent this month</p><p className="total">{formatMoney(summary.total_cents)}</p><p>{summary.budget_cents == null ? 'No monthly budget set' : `of ${formatMoney(summary.budget_cents)} budget`}</p>
      {summary.budget_cents != null && <progress aria-label="Monthly budget used" value={Math.min(summary.total_cents, summary.budget_cents || 1)} max={summary.budget_cents || 1} />}
      {summary.remaining_cents != null && <p>{summary.remaining_cents < 0 ? `${formatMoney(-summary.remaining_cents)} over budget` : `${formatMoney(summary.remaining_cents)} remaining`}</p>}
      <form onSubmit={saveBudget}><label htmlFor="budget">Monthly budget (S$)</label><div><input id="budget" inputMode="decimal" placeholder={summary.budget_cents == null ? '0.00' : (summary.budget_cents / 100).toFixed(2)} value={budget} onChange={event => setBudget(event.target.value)} required /><button disabled={saving}>{saving ? 'Saving...' : 'Save budget'}</button></div></form></div>
      <div className="charts"><div className="card"><h3>By category</h3>{summary.by_category.length ? <div className="chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={summary.by_category}><XAxis dataKey="category" /><YAxis tickFormatter={value => `$${value / 100}`} /><Tooltip formatter={value => formatMoney(Number(value))} /><Bar dataKey="total_cents" name="Spent" fill="#39775c" /></BarChart></ResponsiveContainer></div> : <p>No spending this month yet.</p>}</div>
      <div className="card"><h3>Month over month</h3>{summary.monthly_history.length ? <div className="chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={summary.monthly_history}><XAxis dataKey="month" /><YAxis tickFormatter={value => `$${value / 100}`} /><Tooltip formatter={value => formatMoney(Number(value))} /><Bar dataKey="total_cents" name="Spent" fill="#c28a48" /></BarChart></ResponsiveContainer></div> : <p>No history yet.</p>}</div></div></>}
  </section>
}
