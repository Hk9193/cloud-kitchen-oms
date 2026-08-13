import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { fetchOrders, updateOrderStatus } from '../services/api'
import type { Order, OrderStatus } from '../types'
import AcceptingOrdersToggle from '../components/AcceptingOrdersToggle'
import AutoPrintBill from '../components/AutoPrintBill'

// WHY these four columns specifically (spec section 6): NEW -> ACCEPTED ->
// PREPARING -> READY is the kitchen's own workflow, distinct from the
// Orders page's full lifecycle (which also includes OUT_FOR_DELIVERY,
// COMPLETED, CANCELLED, REJECTED — front-of-house/delivery concerns the
// kitchen doesn't need cluttering its screen).
const BOARD_COLUMNS: OrderStatus[] = ['NEW', 'ACCEPTED', 'PREPARING', 'READY']

const COLUMN_STYLES: Record<OrderStatus, string> = {
  NEW: 'border-amber-300 bg-amber-50',
  ACCEPTED: 'border-blue-300 bg-blue-50',
  PREPARING: 'border-orange-300 bg-orange-50',
  READY: 'border-teal-300 bg-teal-50',
  OUT_FOR_DELIVERY: '',
  COMPLETED: '',
  CANCELLED: '',
  REJECTED: '',
}

// WHY each column has exactly one "next" action instead of reusing the
// Orders page's multi-button transition list: the Kitchen Display is meant
// to be operated fast, on a tablet, mid-rush (spec section 6: "large
// buttons... easily operated from a tablet") — one big obvious next-step
// button beats a kitchen worker having to read and choose among several.
// Cancelling/rejecting an order is still available, just on the Orders page
// where a manager handles exceptions, not on the fast-path kitchen screen.
const NEXT_STEP: Partial<Record<OrderStatus, OrderStatus>> = {
  NEW: 'ACCEPTED',
  ACCEPTED: 'PREPARING',
  PREPARING: 'READY',
  READY: 'OUT_FOR_DELIVERY',
}

function minutesSince(isoDate: string): number {
  return Math.floor((Date.now() - new Date(isoDate).getTime()) / 60000)
}

function OrderCard({ order, onAdvance }: { order: Order; onAdvance: (o: Order) => void }) {
  const elapsed = minutesSince(order.created_at)
  // WHY overdue is defined as >20 minutes in NEW/ACCEPTED/PREPARING: spec
  // section 6 asks for "overdue preparation warnings" but doesn't give a
  // threshold — 20 minutes is a reasonable general cloud-kitchen prep-time
  // ceiling; per-item preparation_time_minutes (already tracked on
  // MenuItem) is the natural input for a smarter per-order threshold once
  // this screen pulls in item-level data in a later pass.
  const isOverdue = elapsed > 20 && order.status !== 'READY'
  const nextStatus = NEXT_STEP[order.status]

  return (
    <div className={`rounded-xl border-2 bg-white p-3 shadow-sm ${isOverdue ? 'border-red-400' : 'border-slate-200'}`}>
      <div className="mb-1.5 flex items-center justify-between">
        <p className="font-semibold text-slate-900">{order.order_number}</p>
        <span className={`text-xs font-medium ${isOverdue ? 'text-red-600' : 'text-slate-400'}`}>
          {elapsed}m {isOverdue ? '⚠ overdue' : ''}
        </span>
      </div>
      <p className="mb-2 text-xs font-medium text-slate-500">{order.platform}</p>
      <ul className="mb-3 text-sm text-slate-700">
        {order.items.map((item) => (
          <li key={item.id}>
            {item.quantity}× {item.item_name}
            {item.special_instructions && (
              <span className="block text-xs italic text-slate-500">"{item.special_instructions}"</span>
            )}
          </li>
        ))}
      </ul>
      {order.special_instructions && (
        <p className="mb-3 rounded bg-amber-50 px-2 py-1 text-xs text-amber-800">{order.special_instructions}</p>
      )}
      {nextStatus && (
        // WHY py-3 (larger than the Orders page's buttons): spec section 6
        // explicitly calls for "large buttons" sized for tablet/touch use in
        // a hot, busy kitchen — this button is deliberately bigger than the
        // desktop-oriented Orders page equivalent.
        <button
          onClick={() => onAdvance(order)}
          className="w-full rounded-lg bg-slate-900 py-3 text-sm font-semibold text-white active:bg-slate-700"
        >
          Mark {nextStatus.replace(/_/g, ' ')}
        </button>
      )}
    </div>
  )
}

export default function KitchenDisplayPage() {
  const queryClient = useQueryClient()

  // WHY autoPrintOrder state: the Kitchen Display's primary action is "Mark
  // Ready" (PREPARING -> READY). When that happens, the Bluetooth/USB thermal
  // printer should immediately print the customer bill (LEE MOMOS receipt
  // with OTP) via the hidden-iframe AutoPrintBill component.
  const [autoPrintOrder, setAutoPrintOrder] = useState<Order | null>(null)

  // WHY one query per column instead of one fetch-all-then-filter-client-side:
  // the backend already supports server-side status filtering
  // (GET /api/orders?status=X) — reusing it per column keeps each column's
  // page_size limit independent and avoids pulling COMPLETED/CANCELLED
  // history into a screen that only shows the active four statuses.
  const queries = BOARD_COLUMNS.map((columnStatus) =>
    useQuery({
      queryKey: ['orders', columnStatus, 'board'],
      queryFn: () => fetchOrders(columnStatus),
      // WHY a tighter 10s poll than the Orders page's 15s: this screen is
      // meant to stay open on a kitchen tablet all shift — a new order
      // needs to appear here fast. Real WebSocket push (Phase 7) removes
      // the need for polling entirely.
      refetchInterval: 10_000,
    })
  )

  const advanceMutation = useMutation({
    mutationFn: ({ orderId, status }: { orderId: string; status: OrderStatus }) => updateOrderStatus(orderId, status),
    onSuccess: (updatedOrder, { status }) => {
      // Auto-print the bill the moment an order moves to READY.
      if (status === 'READY' && updatedOrder) {
        setAutoPrintOrder(updatedOrder)
      }
      queryClient.invalidateQueries({ queryKey: ['orders'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
    },
  })

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Kitchen Display</h1>
          <p className="text-sm text-slate-500">Live board — tap an order to move it forward</p>
        </div>
        <AcceptingOrdersToggle />
      </div>

      {/* WHY the AutoPrintBill is rendered here (outside the column grid): it
          is a hidden iframe, so it doesn't belong in any visual column — it
          just needs to exist in the DOM to trigger the print job. */}
      {autoPrintOrder && <AutoPrintBill order={autoPrintOrder} />}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {BOARD_COLUMNS.map((columnStatus, idx) => {
          const orders = queries[idx].data?.items ?? []
          return (
            <div key={columnStatus} className={`rounded-2xl border-2 p-3 ${COLUMN_STYLES[columnStatus]}`}>
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-sm font-bold uppercase tracking-wide text-slate-700">
                  {columnStatus.replace(/_/g, ' ')}
                </h2>
                <span className="rounded-full bg-white px-2 py-0.5 text-xs font-semibold text-slate-600">
                  {orders.length}
                </span>
              </div>
              <div className="flex flex-col gap-3">
                {orders.length === 0 && <p className="text-xs text-slate-400">No orders</p>}
                {orders.map((order) => (
                  <OrderCard
                    key={order.id}
                    order={order}
                    onAdvance={(o) => {
                      const next = NEXT_STEP[o.status]
                      if (next) advanceMutation.mutate({ orderId: o.id, status: next })
                    }}
                  />
                ))}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
