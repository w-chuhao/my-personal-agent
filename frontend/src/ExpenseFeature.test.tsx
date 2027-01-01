import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, it, vi } from 'vitest'
import DashboardSummary from './components/DashboardSummary'
import AddExpense from './components/AddExpense'
import { api } from './lib/api'

vi.mock('./lib/api', () => ({ api: { request: vi.fn() } }))
const request = vi.mocked(api.request)
const current = { month: '2026-12', currency: 'SGD', total_cents: 1250, by_category: [], monthly_history: [], available_months: ['2026-10', '2026-11', '2026-12', '2027-01'] }
beforeEach(() => { request.mockReset() })

it('navigates only the category month and bounds the available months', async () => {
  request.mockImplementation(async url => url === '/api/summary?month=2026-12' ? current : { ...current, month: '2026-11', total_cents: 2000 })
  const user = userEvent.setup()
  render(<DashboardSummary month="2026-12" revision={0} onUpdated={vi.fn()} />)
  const select = await screen.findByLabelText('Category month')
  expect(within(select).queryByRole('option', { name: '2027-01' })).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Next category month' })).toBeDisabled()
  await user.click(screen.getByRole('button', { name: 'Previous category month' }))
  await waitFor(() => expect(request).toHaveBeenCalledWith('/api/summary?month=2026-11'))
  expect(screen.getByText('S$12.50')).toBeInTheDocument()
  await user.selectOptions(select, '2026-10')
  expect(screen.getByRole('button', { name: 'Previous category month' })).toBeDisabled()
  await user.click(screen.getByRole('button', { name: 'Next category month' }))
  expect(select).toHaveValue('2026-11')
  await user.selectOptions(select, '2026-12')
  expect(screen.getByRole('button', { name: 'Next category month' })).toBeDisabled()
})

it('submits a past Singapore date and groceries in integer cents', async () => {
  request.mockResolvedValue({})
  const refresh = vi.fn(); const user = userEvent.setup()
  render(<AddExpense onUpdated={refresh} />)
  await user.type(screen.getByLabelText('Amount (S$)'), '12.50')
  await user.type(screen.getByLabelText('Description'), 'Market')
  await user.selectOptions(screen.getByLabelText('Category'), 'Groceries')
  await user.clear(screen.getByLabelText('Date'))
  await user.type(screen.getByLabelText('Date'), '2026-10-03')
  await user.click(screen.getByRole('button', { name: 'Add expense' }))
  await waitFor(() => expect(request).toHaveBeenCalledWith('/api/transactions', expect.objectContaining({ method: 'POST', body: JSON.stringify({ amount_cents: 1250, description: 'Market', category: 'Groceries', occurred_at: '2026-10-03T04:00:00.000Z' }) })))
  expect(refresh).toHaveBeenCalledOnce()
})

it('keeps entered expense details after a failed request', async () => {
  request.mockRejectedValue(new Error('offline'))
  const refresh = vi.fn(); const user = userEvent.setup()
  render(<AddExpense onUpdated={refresh} />)
  await user.type(screen.getByLabelText('Amount (S$)'), '5')
  await user.type(screen.getByLabelText('Description'), 'Milk')
  await user.click(screen.getByRole('button', { name: 'Add expense' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Could not add the expense')
  expect(screen.getByLabelText('Description')).toHaveValue('Milk')
  expect(refresh).not.toHaveBeenCalled()
})

