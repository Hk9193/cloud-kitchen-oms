import { useState } from 'react'
import { Printer } from 'lucide-react'
import type { Order } from '../types'

// WHY SGST/CGST are computed as 2.5% each of the subtotal: the user's
// requirement is a flat 2.5% + 2.5% GST split on the bill, independent of
// the per-item GST already tracked in the order. This matches the common
// Indian restaurant bill format for a 5% total GST.
export function computeBillTotals(order: Order) {
  const subtotal = Number(order.subtotal)
  const sgst = subtotal * 0.025
  const cgst = subtotal * 0.025
  const grandTotal = subtotal + sgst + cgst
  return { subtotal, sgst, cgst, grandTotal }
}

export function formatINR(n: number) {
  return `₹${n.toFixed(2)}`
}

// WHY the bill content is extracted into its own component: it's shared by
// the manual "Print Bill" modal AND the automatic print-on-ready flow. Both
// need the exact same receipt layout (LEE MOMOS header, platform, bill no,
// date, item table, SGST/CGST, total, OTP) — extracting it avoids duplicating
// the markup and keeps the two print paths consistent.
export function BillContent({ order, otp }: { order: Order; otp: number }) {
  const { subtotal, sgst, cgst, grandTotal } = computeBillTotals(order)

  const billDate = new Date(order.created_at).toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })

  return (
    <div className="print-area">
      {/* Bill header */}
      <div className="mb-4 border-b border-dashed border-slate-300 pb-4 text-center">
        <h2 className="text-xl font-bold tracking-wide text-slate-900">LEE MOMOS</h2>
        <p className="text-xs text-slate-500">Cloud Kitchen · Order Bill</p>
      </div>

      <div className="mb-4 space-y-1 text-sm text-slate-700">
        <div className="flex justify-between">
          <span className="text-slate-500">Order from</span>
          <span className="font-medium">{order.platform}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-slate-500">Bill No / Order ID</span>
          <span className="font-medium">{order.order_number}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-slate-500">Date</span>
          <span className="font-medium">{billDate}</span>
        </div>
        {order.customer_name && (
          <div className="flex justify-between">
            <span className="text-slate-500">Customer</span>
            <span className="font-medium">{order.customer_name}</span>
          </div>
        )}
      </div>

      <table className="mb-4 w-full text-sm">
        <thead>
          <tr className="border-b border-slate-300 text-left text-xs uppercase tracking-wide text-slate-500">
            <th className="py-1 pr-2">Item</th>
            <th className="py-1 pr-2 text-center">Qty</th>
            <th className="py-1 pr-2 text-right">Price</th>
            <th className="py-1 text-right">Amount</th>
          </tr>
        </thead>
        <tbody>
          {order.items.map((item) => (
            <tr key={item.id} className="border-b border-slate-100">
              <td className="py-1.5 pr-2 text-slate-800">{item.item_name}</td>
              <td className="py-1.5 pr-2 text-center text-slate-600">{item.quantity}</td>
              <td className="py-1.5 pr-2 text-right text-slate-600">{formatINR(Number(item.unit_price))}</td>
              <td className="py-1.5 text-right font-medium text-slate-800">
                {formatINR(Number(item.unit_price) * item.quantity)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="mb-4 space-y-1 border-t border-slate-300 pt-2 text-sm">
        <div className="flex justify-between text-slate-600">
          <span>Subtotal</span>
          <span>{formatINR(subtotal)}</span>
        </div>
        <div className="flex justify-between text-slate-600">
          <span>SGST (2.5%)</span>
          <span>{formatINR(sgst)}</span>
        </div>
        <div className="flex justify-between text-slate-600">
          <span>CGST (2.5%)</span>
          <span>{formatINR(cgst)}</span>
        </div>
        <div className="flex justify-between border-t border-slate-300 pt-2 text-base font-bold text-slate-900">
          <span>Total Bill</span>
          <span>{formatINR(grandTotal)}</span>
        </div>
      </div>

      <div className="mb-4 rounded-lg bg-slate-100 p-3 text-center">
        <p className="text-xs text-slate-500">Order Verification OTP</p>
        <p className="text-2xl font-bold tracking-[0.3em] text-slate-900">{otp}</p>
      </div>
    </div>
  )
}

export default function PrintBill({ order }: { order: Order }) {
  const [showBill, setShowBill] = useState(false)

  // WHY a random 4-digit OTP per print: the customer needs a verification
  // code to confirm the order at pickup/delivery. It's generated fresh each
  // time the bill is opened so a reprint gets a new code.
  const otp = Math.floor(1000 + Math.random() * 9000)

  return (
    <>
      <button
        onClick={() => setShowBill(true)}
        className="flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
      >
        <Printer size={14} />
        Print Bill
      </button>

      {showBill && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4" onClick={() => setShowBill(false)}>
          <div
            className="max-h-[90vh] w-full max-w-sm overflow-y-auto rounded-xl bg-white p-6 shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <BillContent order={order} otp={otp} />

            <div className="mt-4 flex gap-2">
              <button
                onClick={() => window.print()}
                className="flex-1 rounded-lg bg-brand-500 py-2.5 text-sm font-semibold text-white hover:bg-brand-600"
              >
                Print
              </button>
              <button
                onClick={() => setShowBill(false)}
                className="rounded-lg border border-slate-300 px-4 py-2.5 text-sm font-medium text-slate-600 hover:bg-slate-50"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  )
}