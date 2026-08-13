import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Power } from 'lucide-react'
import { fetchRestaurantStatus, updateRestaurantStatus } from '../services/api'
import { useAuth } from '../contexts/AuthContext'

// WHY this is a shared component rather than duplicated on each page: the
// "currently accepting orders" control is used on both the Dashboard and the
// Kitchen Display, and both need the exact same fetch/mutation/optimistic
// update behaviour. Extracting it keeps the two pages consistent and avoids
// copy-pasting the TanStack Query wiring.
export default function AcceptingOrdersToggle() {
  const queryClient = useQueryClient()
  const { user } = useAuth()

  // WHY only OWNER/MANAGER can toggle: flipping the kitchen open/closed is a
  // business decision (backend enforces this too via require_roles) — Kitchen
  // Staff and Cashier should see the status but not be able to change it.
  const canToggle = user?.role === 'OWNER' || user?.role === 'MANAGER'

  const { data, isLoading } = useQuery({
    queryKey: ['restaurant', 'status'],
    queryFn: fetchRestaurantStatus,
    refetchInterval: 30_000,
  })

  const mutation = useMutation({
    mutationFn: (isAccepting: boolean) => updateRestaurantStatus(isAccepting),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['restaurant', 'status'] })
    },
  })

  const isAccepting = data?.is_accepting_orders ?? true

  return (
    <div className="flex items-center gap-3">
      <div className="flex items-center gap-2">
        <span
          className={`inline-block h-2.5 w-2.5 rounded-full ${
            isAccepting ? 'bg-emerald-500' : 'bg-red-500'
          }`}
        />
        <span className="text-sm font-medium text-slate-700">
          {isLoading ? 'Checking…' : isAccepting ? 'Currently accepting orders' : 'Currently not accepting orders'}
        </span>
      </div>

      {canToggle && (
        <button
          onClick={() => mutation.mutate(!isAccepting)}
          disabled={mutation.isPending}
          className={`inline-flex items-center gap-2 rounded-lg px-3 py-1.5 text-sm font-semibold transition-colors disabled:opacity-50 ${
            isAccepting
              ? 'bg-red-50 text-red-700 hover:bg-red-100'
              : 'bg-emerald-50 text-emerald-700 hover:bg-emerald-100'
          }`}
        >
          <Power size={16} />
          {mutation.isPending ? 'Updating…' : isAccepting ? 'Close for orders' : 'Open for orders'}
        </button>
      )}
    </div>
  )
}