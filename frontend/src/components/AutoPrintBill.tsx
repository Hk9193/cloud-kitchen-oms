import { useEffect, useRef } from 'react'
import type { Order } from '../types'

// WHY a hidden iframe for auto-printing instead of window.print() directly:
// window.print() prints the whole page and requires the print dialog to be
// open. A hidden iframe lets us render ONLY the bill content and call
// iframe.contentWindow.print(), which sends the job straight to the OS
// default printer (the user's Bluetooth/USB thermal printer) without
// printing the rest of the app UI.
//
// WHY this works from a "Mark Ready" click: browsers allow print() when
// called synchronously within a user-gesture event handler. The parent
// component mounts this right after the status mutation succeeds, and the
// print fires from that same user-initiated flow.
export default function AutoPrintBill({ order }: { order: Order }) {
  const iframeRef = useRef<HTMLIFrameElement>(null)

  // WHY a fresh OTP per auto-print: the customer needs a verification code
  // on the printed receipt. Generating it here (not in the parent) keeps the
  // auto-print path self-contained.
  const otp = Math.floor(1000 + Math.random() * 9000)

  useEffect(() => {
    const iframe = iframeRef.current
    if (!iframe) return

    // WHY a small delay before printing: the iframe's document needs a moment
    // to render the bill content before print() is called, otherwise the
    // printer can receive a blank page.
    const timer = setTimeout(() => {
      try {
        iframe.contentWindow?.focus()
        iframe.contentWindow?.print()
      } catch (err) {
        console.error('Auto-print failed:', err)
      }
    }, 300)

    return () => clearTimeout(timer)
  }, [])

  return (
    <iframe
      ref={iframeRef}
      title={`bill-${order.order_number}`}
      className="hidden"
      srcDoc={`<!doctype html>
<html>
  <head>
    <style>
      * { margin: 0; padding: 0; box-sizing: border-box; }
      body { font-family: 'Courier New', monospace; width: 80mm; padding: 8px; color: #000; }
      table { width: 100%; border-collapse: collapse; }
      th, td { padding: 2px 4px; font-size: 12px; }
      th { text-align: left; border-bottom: 1px dashed #000; }
      td { border-bottom: 1px solid #eee; }
      .center { text-align: center; }
      .right { text-align: right; }
      .bold { font-weight: bold; }
      .header { text-align: center; margin-bottom: 8px; }
      .header h1 { font-size: 20px; letter-spacing: 1px; }
      .header p { font-size: 11px; }
      .meta { font-size: 12px; margin-bottom: 8px; }
      .meta div { display: flex; justify-content: space-between; padding: 1px 0; }
      .totals { border-top: 1px dashed #000; margin-top: 8px; padding-top: 4px; font-size: 12px; }
      .totals div { display: flex; justify-content: space-between; padding: 1px 0; }
      .grand { border-top: 1px solid #000; margin-top: 4px; padding-top: 4px; font-size: 14px; font-weight: bold; }
      .otp { text-align: center; margin-top: 12px; border: 1px dashed #000; padding: 8px; }
      .otp p { font-size: 11px; }
      .otp .code { font-size: 24px; letter-spacing: 6px; font-weight: bold; }
      .dashed { border-top: 1px dashed #000; margin: 8px 0; }
    </style>
  </head>
  <body>
    <div class="header">
      <h1>LEE MOMOS</h1>
      <p>Cloud Kitchen · Order Bill</p>
    </div>
    <div class="dashed"></div>
    <div class="meta">
      <div><span>Order from</span><span class="bold">${order.platform}</span></div>
      <div><span>Bill No / Order ID</span><span class="bold">${order.order_number}</span></div>
      <div><span>Date</span><span class="bold">${new Date(order.created_at).toLocaleString('en-IN', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })}</span></div>
      ${order.customer_name ? `<div><span>Customer</span><span class="bold">${order.customer_name}</span></div>` : ''}
    </div>
    <div class="dashed"></div>
    <table>
      <thead>
        <tr><th>Item</th><th class="center">Qty</th><th class="right">Price</th><th class="right">Amount</th></tr>
      </thead>
      <tbody>
        ${order.items.map((item) => {
          const amount = Number(item.unit_price) * item.quantity
          return `<tr>
            <td>${item.item_name}</td>
            <td class="center">${item.quantity}</td>
            <td class="right">₹${Number(item.unit_price).toFixed(2)}</td>
            <td class="right">₹${amount.toFixed(2)}</td>
          </tr>`
        }).join('')}
      </tbody>
    </table>
    <div class="totals">
      <div><span>Subtotal</span><span>₹${Number(order.subtotal).toFixed(2)}</span></div>
      <div><span>SGST (2.5%)</span><span>₹${(Number(order.subtotal) * 0.025).toFixed(2)}</span></div>
      <div><span>CGST (2.5%)</span><span>₹${(Number(order.subtotal) * 0.025).toFixed(2)}</span></div>
      <div class="grand"><span>Total Bill</span><span>₹${(Number(order.subtotal) * 1.05).toFixed(2)}</span></div>
    </div>
    <div class="otp">
      <p>Order Verification OTP</p>
      <p class="code">${otp}</p>
    </div>
  </body>
</html>`}
    />
  )
}