import { useState, type FormEvent } from 'react'
import { api } from '../lib/api'
import { parseCents } from '../lib/format'
import { categories, type Category } from '../lib/types'

function singaporeToday() {
  const parts = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Singapore', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date())
  return ['year', 'month', 'day'].map(type => parts.find(part => part.type === type)?.value).join('-')
}

export default function AddExpense({ onUpdated }: { onUpdated: () => void }) {
  const [amount, setAmount] = useState('')
  const [description, setDescription] = useState('')
  const [category, setCategory] = useState<Category>('Other')
  const [date, setDate] = useState(singaporeToday)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const cents = parseCents(amount)
    if (cents === null || cents < 1 || !description.trim() || !date) { setError('Enter a valid amount, description, and date.'); return }
    setSaving(true); setError('')
    try {
      await api.request('/api/transactions', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ amount_cents: cents, description: description.trim(), category, occurred_at: new Date(`${date}T12:00:00+08:00`).toISOString() }) })
      setAmount(''); setDescription(''); setCategory('Other'); setDate(singaporeToday()); onUpdated()
    } catch { setError('Could not add the expense. Please try again.') } finally { setSaving(false) }
  }
  return <section className="card" aria-labelledby="add-expense-title"><h2 id="add-expense-title">Add an expense</h2>
    <form className="edit-form" onSubmit={submit}>
      <label>Amount (S$)<input inputMode="decimal" value={amount} onChange={event => setAmount(event.target.value)} required /></label>
      <label>Description<input value={description} onChange={event => setDescription(event.target.value)} maxLength={200} required /></label>
      <label>Category<select value={category} onChange={event => setCategory(event.target.value as Category)}>{categories.map(item => <option key={item}>{item}</option>)}</select></label>
      <label>Date<input type="date" value={date} onChange={event => setDate(event.target.value)} required /></label>
      {error && <p role="alert" className="error">{error}</p>}
      <button disabled={saving}>{saving ? 'Adding...' : 'Add expense'}</button>
    </form></section>
}
