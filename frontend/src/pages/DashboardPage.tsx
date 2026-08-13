import { useQuery } from '@tanstack/react-query'
import { ShoppingBag, Clock, Flame, CheckCircle2, XCircle, IndianRupee, TrendingUp } from 'lucide-react'
import { fetchTodayOverview } from '../services/api'
import AcceptingOrdersToggle from '../components/AcceptingOrdersToggle'

// WHY this array-of-objects approach for the stat cards instead of writing
// 8 near-identical JSX blocks: adding/reordering a metric later (e.g. once
// Phase 2 wires in real order data) is a one-line change here instead of
// hunting through repeated markup.
function useStatCards() {
  const { data, isLoading } = useQuery({
    queryKey: ['dashboard', 'today'],
    queryFn: fetchTodayOverview,
    // WHY refetchInterval instead of only WebSockets for Phase 1: the
    // real-time WebSocket push (spec section 22) lands in a later phase.
    // Polling every 30s gives a "good enough" live feel now without adding
    // websocket plumbing before there's any order data to push.
    refetchInterval: 30_000,
  })

  const cards = [
    { label: "Today's Revenue", value: data ? `₹${data.todays_revenue.toLocaleString('en-IN')}` : '—', icon: IndianRupee, tone: 'bg-emerald-50 text-emerald-600' },
    { label: 'Total Orders', value: data?.total_orders ?? '—', icon: ShoppingBag, tone: 'bg-blue-50 text-blue-600' },
    { label: 'New Orders', value: data?.new_orders ?? '—', icon: Clock, tone: 'bg-amber-50 text-amber-600' },
    { label: 'Preparing', value: data?.preparing ?? '—', icon: Flame, tone: 'bg-orange-50 text-orange-600' },
    { label: 'Ready', value: data?.ready ?? '—', icon: CheckCircle2, tone: 'bg-teal-50 text-teal-600' },
    { label: 'Completed', value: data?.completed ?? '—', icon: CheckCircle2, tone: 'bg-green-50 text-green-600' },
    { label: 'Cancelled', value: data?.cancelled ?? '—', icon: XCircle, tone: 'bg-red-50 text-red-600' },
    { label: 'Avg Order Value', value: data ? `₹${data.average_order_value.toLocaleString('en-IN')}` : '—', icon: TrendingUp, tone: 'bg-purple-50 text-purple-600' },
  ]

  return { cards, isLoading }
}

export default function DashboardPage() {
  const { cards, isLoading } = useStatCards()

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Today's Overview</h1>
          <p className="text-sm text-slate-500">Live snapshot across all connected platforms</p>
        </div>
        <AcceptingOrdersToggle />
      </div>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {cards.map(({ label, value, icon: Icon, tone }) => (
          <div key={label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className={`mb-3 inline-flex rounded-lg p-2 ${tone}`}>
              <Icon size={18} />
            </div>
            <p className="text-xs font-medium text-slate-500">{label}</p>
            <p className="mt-1 text-xl font-semibold text-slate-900">
              {isLoading ? <span className="inline-block h-6 w-12 animate-pulse rounded bg-slate-200" /> : value}
            </p>
          </div>
        ))}
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-500">
        Platform breakdown, recent orders, and the Kitchen Display System land in Phase 2 and Phase 3.
      </div>
    </div>
  )
}
