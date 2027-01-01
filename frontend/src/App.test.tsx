import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import ChatPanel from './components/ChatPanel'
import DashboardSummary from './components/DashboardSummary'
import TransactionsList from './components/TransactionsList'
import { api } from './lib/api'

vi.mock('./lib/api', () => ({ api: { request: vi.fn() } }))
const request = vi.mocked(api.request)
const transaction = { id: 'a', amount_cents: 1250, currency: 'SGD', category: 'Food', description: 'Lunch', occurred_at: '2026-12-24T04:30:00Z', source: 'web_chat' }
const summary = { month: '2026-12', currency: 'SGD', total_cents: 1250, budget_cents: 10000, remaining_cents: 8750, by_category: [], monthly_history: [] }
beforeEach(() => request.mockReset())

describe('message form', () => {
  it('suggests backdated expenses and monthly spending questions', () => {
    render(<ChatPanel onLogged={vi.fn()} />)
    expect(screen.getByText(/spent \$12\.50 on lunch yesterday/i)).toBeInTheDocument()
    expect(screen.getByText(/how much did I spend this month\?/i)).toBeInTheDocument()
    expect(screen.getByPlaceholderText(/expense or.*spending/i)).toBeInTheDocument()
  })
  it('shows the Singapore date for each logged transaction', async () => {
    request.mockResolvedValueOnce({ reply: 'Logged', logged_transactions: [
      { ...transaction, occurred_at: '2026-12-23T16:30:00Z' },
      { ...transaction, id: 'b', description: 'Dinner', occurred_at: '2026-12-24T16:30:00Z' },
    ], ai_fallback: false })
    const user = userEvent.setup(); render(<ChatPanel onLogged={vi.fn()} />)
    await user.type(screen.getByLabelText('Your message'), 'Lunch yesterday')
    await user.click(screen.getByRole('button', { name: /send message/i }))
    expect(await screen.findByText(/Logged S\$12\.50 · Lunch · 24 Dec 2026, 12:30 am/i)).toBeInTheDocument()
    expect(screen.getByText(/Logged S\$12\.50 · Dinner · 25 Dec 2026, 12:30 am/i)).toBeInTheDocument()
  })
  it('shows loading and the reply after a successful submission', async () => {
    let finish!: (value: unknown) => void
    request.mockImplementationOnce(() => new Promise(resolve => { finish = resolve }))
    const user = userEvent.setup(); const refresh = vi.fn()
    render(<ChatPanel onLogged={refresh} />)
    await user.type(screen.getByLabelText('Your message'), 'Hello')
    await user.click(screen.getByRole('button', { name: /send message/i }))
    expect(screen.getByRole('button', { name: /sending/i })).toBeDisabled()
    expect(request).toHaveBeenCalledWith('/api/chat/message', expect.objectContaining({ method: 'POST', body: JSON.stringify({ message: 'Hello' }) }))
    finish({ reply: 'Received: Hello', logged_transactions: [transaction], ai_fallback: true })
    expect(await screen.findByText('Received: Hello')).toBeInTheDocument()
    expect(screen.getByText(/temporarily unavailable/i)).toBeInTheDocument()
    expect(refresh).toHaveBeenCalledOnce()
  })
  it('shows an error and retries the message after a failed request', async () => {
    request.mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce({ reply: 'Received: Hello', logged_transactions: [], ai_fallback: false })
    const user = userEvent.setup(); render(<ChatPanel onLogged={vi.fn()} />)
    await user.type(screen.getByLabelText('Your message'), 'Hello')
    await user.click(screen.getByRole('button', { name: /send message/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not send')
    await user.click(screen.getByRole('button', { name: /try again/i }))
    expect(await screen.findByText('Received: Hello')).toBeInTheDocument()
  })
})
it('saves the overall budget in cents', async () => {
  request.mockResolvedValueOnce(summary).mockResolvedValueOnce({})
  const user = userEvent.setup(); const refresh = vi.fn()
  render(<DashboardSummary month="2026-12" revision={0} onUpdated={refresh} />)
  await user.type(await screen.findByLabelText('Monthly budget (S$)'), '123.45')
  await user.click(screen.getByRole('button', { name: 'Save budget' }))
  await waitFor(() => expect(request).toHaveBeenCalledWith('/api/budgets/2026-12', expect.objectContaining({ method: 'PUT', body: '{"budget_cents":12345}' })))
  expect(refresh).toHaveBeenCalledOnce()
})
it('edits and deletes a transaction', async () => {
  request.mockResolvedValueOnce({ transactions: [transaction] }).mockResolvedValueOnce(transaction).mockResolvedValueOnce(undefined)
  const user = userEvent.setup(); const refresh = vi.fn()
  render(<TransactionsList month="2026-12" revision={0} onUpdated={refresh} />)
  await user.click(await screen.findByRole('button', { name: 'Edit' }))
  await user.clear(screen.getByLabelText('Amount (S$)')); await user.type(screen.getByLabelText('Amount (S$)'), '15.20')
  await user.click(screen.getByRole('button', { name: 'Save' }))
  await waitFor(() => expect(request).toHaveBeenCalledWith('/api/transactions/a', expect.objectContaining({ method: 'PATCH', body: JSON.stringify({ amount_cents: 1520, description: 'Lunch', category: 'Food' }) })))
  await user.click(await screen.findByRole('button', { name: 'Delete' }))
  await waitFor(() => expect(request).toHaveBeenCalledWith('/api/transactions/a', { method: 'DELETE' }))
  expect(refresh).toHaveBeenCalledTimes(2)
})

it('shows a rate-limit notice and keeps the message for retry', async () => {
  request.mockRejectedValueOnce(new Error('API request failed (429)'))
  const user = userEvent.setup(); render(<ChatPanel onLogged={vi.fn()} />)
  await user.type(screen.getByLabelText('Your message'), 'Lunch')
  await user.click(screen.getByRole('button', { name: 'Send message' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('too many requests')
  expect(screen.getByLabelText('Your message')).toHaveValue('Lunch')
})

it('reports transaction deletion failure and leaves the item visible', async () => {
  request.mockResolvedValueOnce({ transactions: [transaction] }).mockRejectedValueOnce(new Error('offline'))
  const user = userEvent.setup(); const refresh = vi.fn()
  render(<TransactionsList month="2026-12" revision={0} onUpdated={refresh} />)
  await user.click(await screen.findByRole('button', { name: 'Delete' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Could not delete')
  expect(screen.getByText('Lunch')).toBeInTheDocument()
  expect(refresh).not.toHaveBeenCalled()
})
