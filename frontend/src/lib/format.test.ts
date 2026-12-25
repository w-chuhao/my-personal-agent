import { describe, expect, it } from 'vitest'
import { formatMoney, formatSingaporeDate, parseCents, singaporeMonth } from './format'

describe('money and Singapore time', () => {
  it('formats and parses integer cents without rounding invalid input', () => {
    expect(formatMoney(123456)).toBe('S$1,234.56')
    expect(parseCents('S$12.5')).toBe(1250)
    expect(parseCents('0')).toBe(0)
    expect(parseCents('1.234')).toBeNull()
    expect(parseCents('-1')).toBeNull()
  })
  it('formats UTC timestamps in Singapore across a month boundary', () => {
    expect(formatSingaporeDate('2026-12-31T16:30:00Z')).toMatch(/1 Jan 2027.*12:30/)
    expect(singaporeMonth(new Date('2026-12-31T16:30:00Z'))).toBe('2027-01')
  })
})
