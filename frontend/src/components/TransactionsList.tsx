import { useEffect, useState, type FormEvent } from 'react'
import { api } from '../lib/api'
import { formatMoney, formatSingaporeDate, parseCents } from '../lib/format'
import { categories, type Category, type Transaction } from '../lib/types'

export default function TransactionsList({ month, revision, onUpdated }: { month: string; revision: number; onUpdated: () => void }) {
  const [transactions, setTransactions] = useState<Transaction[] | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [editing, setEditing] = useState<string | null>(null)
  const [amount, setAmount] = useState('')
  const [description, setDescription] = useState('')
  const [category, setCategory] = useState<Category>('Other')
  const [reload, setReload] = useState(0)
  useEffect(() => {
    let active = true
    api.request<{ transactions: Transaction[] }>(`/api/transactions?month=${month}`).then(data => { if (active) { setTransactions(data.transactions); setError('') } }).catch(() => { if (active) setError('Could not load transactions.') })
    return () => { active = false }
  }, [month, revision, reload])
  function edit(transaction: Transaction) { setEditing(transaction.id); setAmount((transaction.amount_cents / 100).toFixed(2)); setDescription(transaction.description); setCategory(transaction.category); setError('') }
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const cents = parseCents(amount)
    if (cents === null || cents < 1 || !description.trim()) { setError('Enter a valid amount and description.'); return }
    setBusy(true); setError('')
    try { await api.request(`/api/transactions/${encodeURIComponent(editing ?? '')}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ amount_cents: cents, description: description.trim(), category }) }); setEditing(null); onUpdated() }
    catch { setError('Could not update the transaction. Please try again.') } finally { setBusy(false) }
  }
  async function remove(id: string) {
    setBusy(true); setError('')
    try { await api.request(`/api/transactions/${encodeURIComponent(id)}`, { method: 'DELETE' }); setEditing(null); onUpdated() }
    catch { setError('Could not delete the transaction. Please try again.') } finally { setBusy(false) }
  }
  return <section className="card transactions" aria-labelledby="transactions-title"><p className="eyebrow">The details</p><h2 id="transactions-title">Recent transactions</h2>
    {error && <p role="alert" className="error">{error} {!transactions && <button onClick={() => setReload(value => value + 1)}>Retry</button>}</p>}
    {!transactions && !error && <p role="status">Loading transactions...</p>}
    {transactions?.length === 0 && <p>No transactions this month yet.</p>}
    <ul>{transactions?.map(transaction => <li key={transaction.id}>{editing === transaction.id ? <form onSubmit={save} className="edit-form"><label>Amount (S$)<input value={amount} onChange={event => setAmount(event.target.value)} inputMode="decimal" required /></label><label>Description<input value={description} onChange={event => setDescription(event.target.value)} maxLength={200} required /></label><label>Category<select value={category} onChange={event => setCategory(event.target.value as Category)}>{categories.map(item => <option key={item}>{item}</option>)}</select></label><div><button disabled={busy}>{busy ? 'Saving...' : 'Save'}</button> <button type="button" className="secondary" disabled={busy} onClick={() => setEditing(null)}>Cancel</button></div></form> : <><div><strong>{transaction.description}</strong><p>{transaction.category} · {formatSingaporeDate(transaction.occurred_at)}</p></div><div className="transaction-actions"><strong>{formatMoney(transaction.amount_cents)}</strong><div><button className="secondary" disabled={busy} onClick={() => edit(transaction)}>Edit</button> <button className="secondary" disabled={busy} onClick={() => remove(transaction.id)}>Delete</button></div></div></>}</li>)}</ul>
  </section>
}
