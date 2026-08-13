import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis, CartesianGrid, Line, LineChart } from 'recharts'
import { Plus } from 'lucide-react'
import {
  createExpense,
  fetchBestSellers,
  fetchExpenses,
  fetchPeriodSummary,
  fetchPlatformBreakdown,
  fetchRevenueTrend,
} from '../services/api'

// WHY spec section 12's suggested categories are offered as a <select> with
// a fixed list rather than a free-text-only field: keeps expense reporting
// consistent enough to actually group/compare across categories later,
// while still being just a plain string column on the backend (see
// app/models/expense.py) if an owner needs something outside this list.
const EXPENSE_CATEGORIES = [
  'Ingredients',
  'Packaging',
  'Delivery',
  'Rent',
  'Electricity',
  'Staff',
  'Marketing',
  'Platform Commissions',
  'Other',
]

export default function AnalyticsPage() {
  const queryClient = useQueryClient()
  const { data: summary } = useQuery({ queryKey: ['analytics', 'summary'], queryFn: fetchPeriodSummary })
  const { data: platforms } = useQuery({ queryKey: ['analytics', 'platforms'], queryFn: fetchPlatformBreakdown })
  const { data: trend } = useQuery({ queryKey: ['analytics', 'trend'], queryFn: fetchRevenueTrend })
  const { data: bestSellers } = useQuery({ queryKey: ['analytics', 'best-sellers'], queryFn: fetchBestSellers })
  const { data: expenses } = useQuery({ queryKey: ['expenses'], queryFn: fetchExpenses })

  const [showExpenseForm, setShowExpenseForm] = useState(false)
  const [category, setCategory] = useState(EXPENSE_CATEGORIES[0])
  const [amount, setAmount] = useState('')
  const [expenseDate, setExpenseDate] = useState(() => new Date().toISOString().slice(0, 10))

  const expenseMutation = useMutation({
    mutationFn: createExpense,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['expenses'] })
      queryClient.invalidateQueries({ queryKey: ['analytics', 'summary'] })
      setShowExpenseForm(false)
      setAmount('')
    },
  })

  function handleAddExpense() {
    if (!amount) return
    expenseMutation.mutate({ category, amount: parseFloat(amount), expense_date: expenseDate })
  }

  const trendData = trend?.map((point) => ({ ...point, revenue: parseFloat(point.revenue) })) ?? []

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Analytics</h1>
        <p className="text-sm text-slate-500">Last 7 days</p>
      </div>

      {summary && (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {[
            { label: 'Revenue', value: `₹${summary.revenue}` },
            { label: 'Orders', value: summary.orders },
            { label: 'Avg Order Value', value: `₹${summary.average_order_value}` },
            { label: 'Estimated Profit', value: `₹${summary.estimated_profit}` },
          ].map((card) => (
            <div key={card.label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <p className="text-xs font-medium text-slate-500">{card.label}</p>
              <p className="mt-1 text-xl font-semibold text-slate-900">{card.value}</p>
            </div>
          ))}
        </div>
      )}

      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <h2 className="mb-3 text-sm font-semibold text-slate-700">Revenue trend</h2>
        <div style={{ width: '100%', height: 220 }}>
          <ResponsiveContainer>
            <LineChart data={trendData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Line type="monotone" dataKey="revenue" stroke="#ea580c" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <h2 className="mb-3 text-sm font-semibold text-slate-700">Platform breakdown</h2>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-slate-400">
                <th className="pb-2">Platform</th>
                <th className="pb-2">Orders</th>
                <th className="pb-2">Revenue</th>
                <th className="pb-2">Avg</th>
              </tr>
            </thead>
            <tbody>
              {platforms?.map((row) => (
                <tr key={row.platform} className="border-t border-slate-100">
                  <td className="py-2 font-medium text-slate-800">{row.platform}</td>
                  <td className="py-2 text-slate-600">{row.orders}</td>
                  <td className="py-2 text-slate-600">₹{row.revenue}</td>
                  <td className="py-2 text-slate-600">₹{row.average_order_value}</td>
                </tr>
              ))}
              {platforms?.length === 0 && (
                <tr>
                  <td colSpan={4} className="py-4 text-center text-xs text-slate-400">No completed orders yet</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <h2 className="mb-3 text-sm font-semibold text-slate-700">Best sellers</h2>
          <div style={{ width: '100%', height: 200 }}>
            <ResponsiveContainer>
              <BarChart data={bestSellers?.map((b) => ({ ...b, revenue: parseFloat(b.revenue) })) ?? []} layout="vertical" margin={{ left: 10 }}>
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis dataKey="item_name" type="category" width={110} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="quantity_sold" fill="#ea580c" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-700">Expenses</h2>
          <button
            onClick={() => setShowExpenseForm((v) => !v)}
            className="flex items-center gap-1 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white"
          >
            <Plus size={14} /> Log expense
          </button>
        </div>

        {showExpenseForm && (
          <div className="mb-4 flex flex-col gap-2 rounded-lg bg-slate-50 p-3 sm:flex-row sm:items-end">
            <select value={category} onChange={(e) => setCategory(e.target.value)} className="rounded-lg border border-slate-300 px-3 py-2 text-sm">
              {EXPENSE_CATEGORIES.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
            <input type="number" placeholder="Amount" value={amount} onChange={(e) => setAmount(e.target.value)} className="w-28 rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            <input type="date" value={expenseDate} onChange={(e) => setExpenseDate(e.target.value)} className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
            <button onClick={handleAddExpense} disabled={expenseMutation.isPending} className="rounded-lg bg-brand-500 px-4 py-2 text-sm font-medium text-white disabled:opacity-50">
              Save
            </button>
          </div>
        )}

        <table className="w-full text-sm">
          <tbody>
            {expenses?.slice(0, 8).map((exp) => (
              <tr key={exp.id} className="border-t border-slate-100">
                <td className="py-2 text-slate-600">{exp.expense_date}</td>
                <td className="py-2 font-medium text-slate-800">{exp.category}</td>
                <td className="py-2 text-right text-slate-600">₹{exp.amount}</td>
              </tr>
            ))}
            {expenses?.length === 0 && (
              <tr>
                <td colSpan={3} className="py-4 text-center text-xs text-slate-400">No expenses logged yet</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
