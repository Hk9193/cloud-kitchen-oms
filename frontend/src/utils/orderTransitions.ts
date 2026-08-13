import type { OrderStatus } from '../types'

// WHY this list is duplicated from backend app/schemas/order.py's
// VALID_TRANSITIONS instead of fetched from the API: it's tiny, essentially
// static business logic, and having it available synchronously lets the UI
// render the right buttons without an extra round-trip. The backend is
// still the enforcement point — if this ever drifted out of sync, the
// backend would reject an invalid transition with a 400 regardless of what
// the frontend rendered.
const VALID_TRANSITIONS: Record<OrderStatus, OrderStatus[]> = {
  NEW: ['ACCEPTED', 'REJECTED', 'CANCELLED'],
  ACCEPTED: ['PREPARING', 'CANCELLED'],
  PREPARING: ['READY', 'CANCELLED'],
  READY: ['OUT_FOR_DELIVERY', 'COMPLETED', 'CANCELLED'],
  OUT_FOR_DELIVERY: ['COMPLETED', 'CANCELLED'],
  COMPLETED: [],
  CANCELLED: [],
  REJECTED: [],
}

export function getValidNextStatuses(current: OrderStatus): OrderStatus[] {
  return VALID_TRANSITIONS[current]
}
