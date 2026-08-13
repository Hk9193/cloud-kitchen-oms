import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { X, Plus, Minus, Trash2 } from 'lucide-react'
import { createOrder, fetchMenu } from '../services/api'
import type { CreateOrderItemInput, OrderPlatform } from '../types'

const PLATFORMS: OrderPlatform[] = ['MANUAL', 'DIRECT', 'ZOMATO', 'SWIGGY', 'MAGICPIN', 'TWING', 'ONDC']

interface CartLine extends CreateOrderItemInput {
  key: string
}

export function NewOrderModal({ onClose }: { onClose: () => void }) {
  const queryClient = useQueryClient()
  const { data: categories } = useQuery({ queryKey: ['menu'], queryFn: fetchMenu })

  const [platform, setPlatform] = useState<OrderPlatform>('MANUAL')
  const [customerName, setCustomerName] = useState('')
  const [cart, setCart] = useState<CartLine[]>([])

  const mutation = useMutation({
    mutationFn: createOrder,
    onSuccess: () => {
      // WHY invalidate both 'orders' and 'dashboard' queries: a new order
      // changes both the orders list AND the Today's Overview counts —
      // invalidating only one would leave the other showing stale numbers
      // until the next 30s poll.
      queryClient.invalidateQueries({ queryKey: ['orders'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      onClose()
    },
  })

  function addItem(itemId: string, name: string, price: number) {
    setCart((prev) => {
      const existing = prev.find((line) => line.menu_item_id === itemId)
      if (existing) {
        return prev.map((line) =>
          line.menu_item_id === itemId ? { ...line, quantity: line.quantity + 1 } : line
        )
      }
      return [...prev, { key: itemId, menu_item_id: itemId, item_name: name, quantity: 1, unit_price: price }]
    })
  }

  function changeQuantity(key: string, delta: number) {
    setCart((prev) =>
      prev
        .map((line) => (line.key === key ? { ...line, quantity: line.quantity + delta } : line))
        .filter((line) => line.quantity > 0)
    )
  }

  function removeItem(key: string) {
    setCart((prev) => prev.filter((line) => line.key !== key))
  }

  const total = cart.reduce((sum, line) => sum + line.unit_price * line.quantity, 0)

  function handleSubmit() {
    if (cart.length === 0) return
    mutation.mutate({
      platform,
      customer_name: customerName || undefined,
      items: cart.map(({ key: _key, ...rest }) => rest),
    })
  }

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/40 md:items-center">
      <div className="flex max-h-[90vh] w-full max-w-2xl flex-col rounded-t-2xl bg-white md:rounded-2xl">
        <div className="flex items-center justify-between border-b border-slate-200 p-4">
          <h2 className="text-lg font-semibold text-slate-900">New Order</h2>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600">
            <X size={22} />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4">
          <div className="mb-4 flex flex-col gap-3 sm:flex-row">
            <div className="flex-1">
              <label className="mb-1 block text-sm font-medium text-slate-700">Platform</label>
              <select
                value={platform}
                onChange={(e) => setPlatform(e.target.value as OrderPlatform)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {PLATFORMS.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </div>
            <div className="flex-1">
              <label className="mb-1 block text-sm font-medium text-slate-700">Customer name (optional)</label>
              <input
                value={customerName}
                onChange={(e) => setCustomerName(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                placeholder="Walk-in"
              />
            </div>
          </div>

          <h3 className="mb-2 text-sm font-medium text-slate-700">Add items from menu</h3>
          <div className="mb-4 flex flex-col gap-3">
            {categories?.map((category) => (
              <div key={category.id}>
                <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-400">
                  {category.name}
                </p>
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
                  {category.menu_items
                    .filter((item) => item.is_active && !item.is_out_of_stock)
                    .map((item) => (
                      <button
                        key={item.id}
                        onClick={() => addItem(item.id, item.name, parseFloat(item.price))}
                        className="rounded-lg border border-slate-200 px-3 py-2 text-left text-sm hover:border-brand-500 hover:bg-brand-50"
                      >
                        <p className="font-medium text-slate-800">{item.name}</p>
                        <p className="text-xs text-slate-500">₹{item.price}</p>
                      </button>
                    ))}
                </div>
              </div>
            ))}
          </div>

          {cart.length > 0 && (
            <div className="rounded-xl border border-slate-200">
              <p className="border-b border-slate-200 px-3 py-2 text-sm font-medium text-slate-700">Cart</p>
              {cart.map((line) => (
                <div key={line.key} className="flex items-center justify-between gap-2 border-b border-slate-100 px-3 py-2 last:border-0">
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm text-slate-800">{line.item_name}</p>
                    <p className="text-xs text-slate-500">₹{line.unit_price} each</p>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <button onClick={() => changeQuantity(line.key, -1)} className="rounded bg-slate-100 p-1">
                      <Minus size={14} />
                    </button>
                    <span className="w-5 text-center text-sm">{line.quantity}</span>
                    <button onClick={() => changeQuantity(line.key, 1)} className="rounded bg-slate-100 p-1">
                      <Plus size={14} />
                    </button>
                    <button onClick={() => removeItem(line.key)} className="ml-1 text-red-500">
                      <Trash2 size={16} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="border-t border-slate-200 p-4">
          {mutation.isError && (
            <p className="mb-2 text-sm text-red-600">Could not place the order. Please try again.</p>
          )}
          <div className="mb-3 flex items-center justify-between text-sm">
            <span className="text-slate-500">Subtotal (tax calculated on submit)</span>
            <span className="font-semibold text-slate-900">₹{total.toFixed(2)}</span>
          </div>
          <button
            onClick={handleSubmit}
            disabled={cart.length === 0 || mutation.isPending}
            className="w-full rounded-lg bg-brand-500 py-2.5 text-sm font-medium text-white disabled:opacity-50"
          >
            {mutation.isPending ? 'Placing order...' : 'Place Order'}
          </button>
        </div>
      </div>
    </div>
  )
}
