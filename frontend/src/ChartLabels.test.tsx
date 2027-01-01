import { cloneElement, isValidElement, type ReactElement } from 'react'
import { render, screen, within } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import DashboardSummary from './components/DashboardSummary'
import { api } from './lib/api'

vi.mock('./lib/api', () => ({ api: { request: vi.fn() } }))
vi.mock('recharts', async importOriginal => {
  const original = await importOriginal<typeof import('recharts')>()
  return { ...original, ResponsiveContainer: ({ children }: { children: ReactElement }) => isValidElement(children) ? cloneElement(children, { width: 600, height: 220 } as object) : null }
})

it('shows formatted values above category and history bars', async () => {
  vi.mocked(api.request).mockResolvedValue({ month: '2026-12', currency: 'SGD', total_cents: 1250, by_category: [{ category: 'Groceries', total_cents: 1250 }], monthly_history: [{ month: '2026-11', total_cents: 2345 }] })
  const { container } = render(<DashboardSummary month="2026-12" revision={0} onUpdated={vi.fn()} />)
  await screen.findByText('Spent this month')
  const cards = container.querySelectorAll('.charts .card')
  expect(within(cards[0] as HTMLElement).getByText('Groceries')).toBeInTheDocument()
  expect(await within(cards[0] as HTMLElement).findByText('S$12.50', {}, { timeout: 3000 })).toBeInTheDocument()
  expect(await within(cards[1] as HTMLElement).findByText('S$23.45', {}, { timeout: 3000 })).toBeInTheDocument()
})

