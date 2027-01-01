export const categories = ['Food', 'Groceries', 'Transport', 'Shopping', 'Bills', 'Entertainment', 'Other'] as const
export type Category = typeof categories[number]
export interface Transaction {
  id: string
  amount_cents: number
  currency: string
  category: Category
  description: string
  occurred_at: string
  source: 'web_chat' | 'web_manual' | 'telegram'
}
export interface FinanceSummary {
  month: string
  currency: string
  total_cents: number
  budget_cents?: number | null
  remaining_cents?: number | null
  by_category: { category: Category; total_cents: number }[]
  available_months?: string[]
  monthly_history: { month: string; total_cents: number; budget_cents?: number | null }[]
}
export interface ChatResponse {
  reply: string
  logged_transactions: Transaction[]
  ai_fallback: boolean
}
