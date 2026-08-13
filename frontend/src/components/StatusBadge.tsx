import type { OrderStatus } from '../types'

// WHY a single shared lookup instead of a switch/if-chain inline in every
// page that shows a status: the Kitchen Display System (Phase 3) will need
// the exact same color coding for its columns/cards — centralizing it here
// means both places stay visually consistent by construction, not by
// copy-pasting the same colors twice.
const STATUS_STYLES: Record<OrderStatus, string> = {
  NEW: 'bg-amber-100 text-amber-800',
  ACCEPTED: 'bg-blue-100 text-blue-800',
  PREPARING: 'bg-orange-100 text-orange-800',
  READY: 'bg-teal-100 text-teal-800',
  OUT_FOR_DELIVERY: 'bg-indigo-100 text-indigo-800',
  COMPLETED: 'bg-green-100 text-green-800',
  CANCELLED: 'bg-red-100 text-red-800',
  REJECTED: 'bg-red-100 text-red-800',
}

export function StatusBadge({ status }: { status: OrderStatus }) {
  return (
    <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-medium ${STATUS_STYLES[status]}`}>
      {status.replace(/_/g, ' ')}
    </span>
  )
}
