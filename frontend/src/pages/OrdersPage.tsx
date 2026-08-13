import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Plus, Sparkles } from 'lucide-react'
import { fetchOrders, updateOrderStatus, simulateOrder } from '../services/api'
import type { Order, OrderStatus } from '../types'
import { StatusBadge } from '../components/StatusBadge'
import { getValidNextStatuses } from '../utils/orderTransitions'
import { NewOrderModal } from '../components/NewOrderModal'
import PrintBill from '../components/PrintBill'
import AutoPrintBill from '../components/AutoPrintBill'

const FILTER_TABS: { label: string; value: OrderStatus | undefined }[] = [
  { label: 'All', value: undefined },
  { label: 'New', value: 'NEW' },
  { label: 'Accepted', value: 'ACCEPTED' },
  { label: 'Preparing', value: 'PREPARING' },
  { label: 'Ready', value: 'READY' },
  { label: 'Completed', value: 'COMPLETED' },
  { label: 'Cancelled', value: 'CANCELLED' },
]

export default function OrdersPage() {
  const [filter, setFilter] = useState<OrderStatus | undefined>(undefined)
  const [showNewOrder, setShowNewOrder] = useState(false)
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['orders', filter],
    queryFn: () => fetchOrders(filter),
    refetchInterval: 15_000,
  })

  // WHY autoPrintOrder state: when an order is marked READY, the kitchen's
  // Bluetooth/USB thermal printer should immediately print the bill (LEE
  // MOMOS receipt with OTP). We hold the freshly-updated order here and render
  // an AutoPrintBill for it — the iframe fires print() automatically, routing
  // the job to the OS default printer.
  const [autoPrintOrder, setAutoPrintOrder] = useState<Order | null>(null)

  const statusMutation = useMutation({
    mutationFn: ({ orderId, status }: { orderId: string; status: OrderStatus }) =>
      updateOrderStatus(orderId, status),
    onSuccess: (updatedOrder, { status }) => {
      // Auto-print the bill the moment an order becomes READY.
      if (status === 'READY' && updatedOrder) {
        setAutoPrintOrder(updatedOrder)
      }
      queryClient.invalidateQueries({ queryKey: ['orders'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
    },
  })

  // WHY a simulate mutation lives on the Orders page rather than a separate
  // "Developer Tools" screen: spec section 31 frames "Simulate Order"
  // buttons as sitting alongside real order management, so a demo user (or
  // the owner testing the system pre-launch, per spec section 32) can
  // generate realistic traffic without leaving the screen they're already
  // testing against.
  const simulateMutation = useMutation({
    mutationFn: simulateOrder,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['orders'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
    },
  })

  return (
    <div className="flex flex-col gap-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Orders</h1>
          <p className="text-sm text-slate-500">All platforms, one queue</p>
        </div>
        <button
          onClick={() => setShowNewOrder(true)}
          className="flex items-center gap-1.5 rounded-lg bg-brand-500 px-3.5 py-2 text-sm font-medium text-white hover:bg-brand-600"
        >
          <Plus size={16} />
          New Order
        </button>
      </div>

      <div className="flex flex-wrap gap-2 rounded-xl border border-dashed border-slate-300 bg-white p-3">
        <span className="flex items-center gap-1 text-xs font-medium text-slate-500">
          <Sparkles size={14} /> Simulate an order:
        </span>
        {(['ZOMATO', 'SWIGGY', 'MAGICPIN', 'TWING', 'ONDC'] as const).map((platform) => (
          <button
            key={platform}
            onClick={() => simulateMutation.mutate(platform)}
            disabled={simulateMutation.isPending}
            className="rounded-full border border-slate-200 px-3 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50 disabled:opacity-50"
          >
            {platform}
          </button>
        ))}
      </div>

      <div className="flex gap-2 overflow-x-auto pb-1">
        {FILTER_TABS.map((tab) => (
          <button
            key={tab.label}
            onClick={() => setFilter(tab.value)}
            className={`shrink-0 rounded-full px-3.5 py-1.5 text-sm font-medium ${
              filter === tab.value ? 'bg-brand-500 text-white' : 'bg-white text-slate-600 border border-slate-200'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div className="flex flex-col gap-3">
        {isLoading && <p className="text-sm text-slate-500">Loading orders...</p>}

        {!isLoading && data?.items.length === 0 && (
          <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
            No orders here yet.
          </div>
        )}

        {data?.items.map((order) => {
          const nextStatuses = getValidNextStatuses(order.status)
          return (
            <div key={order.id} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="font-medium text-slate-900">{order.order_number}</p>
                  <p className="text-xs text-slate-500">
                    {order.platform} · {order.customer_name || 'No name'} ·{' '}
                    {new Date(order.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </p>
                </div>
                <StatusBadge status={order.status} />
              </div>

              <ul className="mb-3 text-sm text-slate-600">
                {order.items.map((item) => (
                  <li key={item.id}>
                    {item.quantity}× {item.item_name}
                  </li>
                ))}
              </ul>

              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <p className="text-sm font-semibold text-slate-900">₹{order.total_amount}</p>
                  <PrintBill order={order} />
                </div>
                {nextStatuses.length > 0 && (
                  <div className="flex flex-wrap gap-2">
                    {nextStatuses.map((next) => (
                      <button
                        key={next}
                        onClick={() => statusMutation.mutate({ orderId: order.id, status: next })}
                        disabled={statusMutation.isPending}
                        className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                      >
                        Mark {next.replace(/_/g, ' ')}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )
        })}
      </div>

      {showNewOrder && <NewOrderModal onClose={() => setShowNewOrder(false)} />}
      {autoPrintOrder && <AutoPrintBill order={autoPrintOrder} />}
    </div>
  )
}
