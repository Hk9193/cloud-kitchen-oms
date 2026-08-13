import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { AlertTriangle, Plus, Minus } from 'lucide-react'
import { adjustStock, createInventoryItem, fetchInventory } from '../services/api'
import type { StockUnit } from '../types'

const UNITS: StockUnit[] = ['KG', 'G', 'L', 'ML', 'PIECE', 'PACK']

export default function InventoryPage() {
  const queryClient = useQueryClient()
  const { data: items, isLoading } = useQuery({ queryKey: ['inventory'], queryFn: fetchInventory })

  const [showAddForm, setShowAddForm] = useState(false)
  const [name, setName] = useState('')
  const [unit, setUnit] = useState<StockUnit>('KG')
  const [initialStock, setInitialStock] = useState('')
  const [minStock, setMinStock] = useState('')

  const createMutation = useMutation({
    mutationFn: createInventoryItem,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['inventory'] })
      setShowAddForm(false)
      setName('')
      setInitialStock('')
      setMinStock('')
    },
  })

  const adjustMutation = useMutation({
    mutationFn: ({ id, delta }: { id: string; delta: number }) => adjustStock(id, delta),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['inventory'] }),
  })

  const lowStockCount = items?.filter((i) => i.is_low_stock).length ?? 0

  function handleAdd() {
    if (!name || !initialStock || !minStock) return
    createMutation.mutate({
      name,
      unit,
      current_stock: parseFloat(initialStock),
      minimum_stock: parseFloat(minStock),
    })
  }

  return (
    <div className="flex flex-col gap-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Inventory</h1>
          <p className="text-sm text-slate-500">
            {lowStockCount > 0 ? `${lowStockCount} item${lowStockCount > 1 ? 's' : ''} low on stock` : 'All stock levels healthy'}
          </p>
        </div>
        <button
          onClick={() => setShowAddForm((v) => !v)}
          className="flex items-center gap-1.5 rounded-lg bg-brand-500 px-3.5 py-2 text-sm font-medium text-white hover:bg-brand-600"
        >
          <Plus size={16} />
          Add Item
        </button>
      </div>

      {showAddForm && (
        <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:flex-row sm:items-end">
          <div className="flex-1">
            <label className="mb-1 block text-xs font-medium text-slate-700">Ingredient name</label>
            <input value={name} onChange={(e) => setName(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" placeholder="e.g. Chicken" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Unit</label>
            <select value={unit} onChange={(e) => setUnit(e.target.value as StockUnit)} className="rounded-lg border border-slate-300 px-3 py-2 text-sm">
              {UNITS.map((u) => (
                <option key={u} value={u}>{u}</option>
              ))}
            </select>
          </div>
          <div className="w-28">
            <label className="mb-1 block text-xs font-medium text-slate-700">Starting stock</label>
            <input type="number" value={initialStock} onChange={(e) => setInitialStock(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <div className="w-28">
            <label className="mb-1 block text-xs font-medium text-slate-700">Minimum stock</label>
            <input type="number" value={minStock} onChange={(e) => setMinStock(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
          </div>
          <button onClick={handleAdd} disabled={createMutation.isPending} className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-50">
            Save
          </button>
        </div>
      )}

      {isLoading && <p className="text-sm text-slate-500">Loading inventory...</p>}

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {items?.map((item) => (
          <div key={item.id} className={`rounded-xl border bg-white p-4 shadow-sm ${item.is_low_stock ? 'border-red-300' : 'border-slate-200'}`}>
            <div className="mb-2 flex items-start justify-between">
              <div>
                <p className="font-medium text-slate-900">{item.name}</p>
                <p className="text-xs text-slate-500">Min: {item.minimum_stock} {item.unit}</p>
              </div>
              {item.is_low_stock && (
                <span className="flex items-center gap-1 rounded-full bg-red-100 px-2 py-0.5 text-xs font-medium text-red-700">
                  <AlertTriangle size={12} /> LOW STOCK
                </span>
              )}
            </div>
            <p className="mb-3 text-2xl font-semibold text-slate-900">
              {item.current_stock} <span className="text-sm font-normal text-slate-500">{item.unit}</span>
            </p>
            <div className="flex gap-2">
              <button
                onClick={() => adjustMutation.mutate({ id: item.id, delta: -1 })}
                disabled={adjustMutation.isPending}
                className="flex flex-1 items-center justify-center gap-1 rounded-lg bg-slate-100 py-2 text-sm font-medium text-slate-700 hover:bg-slate-200"
              >
                <Minus size={14} /> 1 {item.unit}
              </button>
              <button
                onClick={() => adjustMutation.mutate({ id: item.id, delta: 1 })}
                disabled={adjustMutation.isPending}
                className="flex flex-1 items-center justify-center gap-1 rounded-lg bg-slate-100 py-2 text-sm font-medium text-slate-700 hover:bg-slate-200"
              >
                <Plus size={14} /> 1 {item.unit}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
