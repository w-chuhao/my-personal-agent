import { useState } from 'react'
import AddExpense from './components/AddExpense'
import ChatPanel from './components/ChatPanel'
import DashboardSummary from './components/DashboardSummary'
import TransactionsList from './components/TransactionsList'
import { singaporeMonth } from './lib/format'

export default function App() {
  const [revision, setRevision] = useState(0)
  const month = singaporeMonth()
  const refresh = () => setRevision(value => value + 1)
  return <main className="page"><header><span className="brand">Lumi</span><span className="label">YOUR FINANCE SPACE</span></header><div className="intro-block"><p className="eyebrow">A little clarity, every day</p><h1>Make room for what matters.</h1><p>Your spending, all in one calm place.</p></div><div className="layout"><div><ChatPanel onLogged={refresh} /><AddExpense onUpdated={refresh} /><TransactionsList month={month} revision={revision} onUpdated={refresh} /></div><DashboardSummary month={month} revision={revision} onUpdated={refresh} /></div><footer>Made for the little things.</footer></main>
}
