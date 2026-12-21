import { useState, type FormEvent } from 'react'

const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '')

export default function App() {
  const [message, setMessage] = useState('')
  const [reply, setReply] = useState('')
  const [error, setError] = useState(false)
  const [loading, setLoading] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (loading || !message || message.length > 500) return
    setLoading(true)
    setError(false)
    setReply('')
    try {
      const response = await fetch(`${apiBaseUrl}/api/dry-run/message`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message }),
      })
      if (!response.ok) throw new Error('Request failed')
      const data: unknown = await response.json()
      if (typeof data !== 'object' || data === null || !('reply' in data) || typeof data.reply !== 'string') {
        throw new Error('Invalid response')
      }
      setReply(data.reply)
    } catch {
      setError(true)
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="page">
      <header><span className="brand">Lumi</span><span className="label">DRY RUN</span></header>
      <section className="content" aria-labelledby="page-title">
        <p className="eyebrow">A small place to begin</p>
        <h1 id="page-title">Say hello to Lumi.</h1>
        <p className="intro">Send a message to try the connection. Lumi will reply with what it received.</p>
        <form onSubmit={submit}>
          <div className="field-heading"><label htmlFor="message">Your message</label><span>{message.length} / 500</span></div>
          <textarea id="message" value={message} onChange={(event) => setMessage(event.target.value)} maxLength={500} required disabled={loading} placeholder="Type a message..." rows={5} />
          <button type="submit" disabled={loading || !message}>{loading ? 'Sending...' : error ? 'Try again' : 'Send message'} <span aria-hidden="true">→</span></button>
        </form>
        {loading && <p role="status" className="feedback">Sending your message...</p>}
        {error && <p role="alert" className="feedback error">Could not send your message. Please try again.</p>}
        {reply && <div className="reply" role="status"><p className="eyebrow">LUMI REPLIED</p><p>{reply}</p></div>}
      </section>
      <footer>Made for the little things.</footer>
    </main>
  )
}
