import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { PackageX, PackageCheck } from 'lucide-react'
import { fetchMenu, toggleMenuItemStock } from '../services/api'

// WHY toggle-stock is the only write action wired into this page for
// Phase 2: full add/edit/delete forms for menu items are real product
// surface area (image upload, category assignment, GST, prep time — spec
// section 7 in full) that deserves its own dedicated build pass rather than
// being squeezed in alongside Orders/Inventory/Analytics/Kitchen Display in
// the same session. Out-of-stock toggling is the one action kitchen staff
// need multiple times a day, so it's the one this page ships with now.
export default function MenuPage() {
  const queryClient = useQueryClient()
  const { data: categories, isLoading } = useQuery({ queryKey: ['menu'], queryFn: fetchMenu })

  const toggleMutation = useMutation({
    mutationFn: toggleMenuItemStock,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['menu'] }),
  })

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Menu</h1>
        <p className="text-sm text-slate-500">Tap an item to mark it in or out of stock</p>
      </div>

      {isLoading && <p className="text-sm text-slate-500">Loading menu...</p>}

      {categories?.map((category) => (
        <div key={category.id}>
          <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">{category.name}</h2>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {category.menu_items.map((item) => (
              <div
                key={item.id}
                className={`rounded-xl border bg-white p-4 shadow-sm ${
                  item.is_out_of_stock ? 'border-red-200 opacity-70' : 'border-slate-200'
                }`}
              >
                <div className="mb-2 flex items-start justify-between gap-2">
                  <div>
                    <p className="font-medium text-slate-900">{item.name}</p>
                    <p className="text-xs text-slate-500">
                      ₹{item.price} · GST {item.gst_percentage}% · {item.preparation_time_minutes} min prep
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => toggleMutation.mutate(item.id)}
                  disabled={toggleMutation.isPending}
                  className={`flex w-full items-center justify-center gap-1.5 rounded-lg px-3 py-2 text-xs font-medium ${
                    item.is_out_of_stock
                      ? 'bg-green-50 text-green-700 hover:bg-green-100'
                      : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                  }`}
                >
                  {item.is_out_of_stock ? (
                    <>
                      <PackageCheck size={14} /> Mark back in stock
                    </>
                  ) : (
                    <>
                      <PackageX size={14} /> Mark out of stock
                    </>
                  )}
                </button>
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}
