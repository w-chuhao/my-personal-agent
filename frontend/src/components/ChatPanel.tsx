import { useState, type FormEvent } from 'react'
import { api } from '../lib/api'
import { formatMoney, formatSingaporeDate } from '../lib/format'
import type { ChatResponse } from '../lib/types'

export default function ChatPanel({ onLogged }: { onLogged: () => void }) {
  const [message, setMessage] = useState('')
  const [responses, setResponses] = useState<ChatResponse[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!message.trim() || loading) return
    setLoading(true)
    setError('')
    try {
      const response = await api.request<ChatResponse>('/api/chat/message', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: message.trim() }) })
      setResponses(previous => [...previous, response])
      setMessage('')
      if (response.logged_transactions.length) onLogged()
    } catch (err) {
      setError(err instanceof Error && err.message.includes('(429)') ? 'Lumi is receiving too many requests. Please try again shortly.' : 'Could not send your message. Please try again.')
    } finally { setLoading(false) }
  }
  return <section className="card chat" aria-labelledby="chat-title">
    <p className="eyebrow">Your finance companion</p><h2 id="chat-title">Tell Lumi about your day.</h2>
    <p>Log an expense or ask for a monthly category breakdown. Try “spent $12.50 on lunch yesterday” or “how much did I spend this month?”.</p>
    <div aria-live="polite">{responses.map((response, index) => <div className="reply" key={index}><p>{response.reply}</p>{response.logged_transactions.map(transaction => <p key={transaction.id}>Logged {formatMoney(transaction.amount_cents)} · {transaction.description} · {formatSingaporeDate(transaction.occurred_at)}</p>)}{response.ai_fallback && <p>Lumi is temporarily unavailable. Please try again later.</p>}</div>)}</div>
    <form onSubmit={submit}><label htmlFor="message">Your message</label><textarea id="message" value={message} onChange={event => setMessage(event.target.value)} maxLength={1000} rows={3} placeholder="Log an expense or ask about spending" disabled={loading} required /><button disabled={loading || !message.trim()}>{loading ? 'Sending...' : error ? 'Try again' : 'Send message'}</button></form>
    {error && <p role="alert" className="error">{error}</p>}
  </section>
}
