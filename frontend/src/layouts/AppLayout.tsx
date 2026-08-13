import type { ReactNode } from 'react'
import { NavLink } from 'react-router-dom'
import { LayoutDashboard, UtensilsCrossed, ClipboardList, Package, BarChart3, LogOut, ChefHat, MonitorSmartphone } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { useOrderEvents } from '../hooks/useOrderEvents'

// WHY one nav-items array feeding both the desktop sidebar and the mobile
// bottom nav: keeps the two navs from drifting out of sync as pages get
// added in later phases (Kitchen Display, Menu, Inventory, Analytics).
const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/orders', label: 'Orders', icon: ClipboardList },
  { to: '/kitchen', label: 'Kitchen', icon: MonitorSmartphone },
  { to: '/menu', label: 'Menu', icon: UtensilsCrossed },
  { to: '/inventory', label: 'Inventory', icon: Package },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
]

export function AppLayout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth()
  // WHY called here (once, in the shell every protected page renders
  // inside) instead of in each individual page: a single websocket
  // connection shared for the whole authenticated session, rather than one
  // per page that opens/closes on every navigation — matches spec section
  // 22's "all connected devices should receive the update immediately"
  // without reconnecting every time the user switches tabs.
  useOrderEvents()

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* WHY hidden on mobile (md:flex) and a fixed-width column above that:
          spec section 15 asks for "Sidebar + dashboard" on desktop and a
          "collapsible sidebar" on tablet — for Phase 1 we ship the simpler
          always-visible-above-tablet-breakpoint sidebar; a collapse toggle
          is a straightforward follow-up once more nav items exist. */}
      <aside className="sticky top-0 hidden h-screen w-60 flex-col border-r border-slate-200 bg-white md:flex">
        <div className="flex items-center gap-2 border-b border-slate-200 px-5 py-5">
          <div className="rounded-lg bg-brand-500 p-1.5 text-white">
            <ChefHat size={20} />
          </div>
          <span className="font-semibold text-slate-900">Cloud Kitchen OMS</span>
        </div>

        <nav className="flex flex-1 flex-col gap-1 p-3">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                  isActive ? 'bg-brand-50 text-brand-700' : 'text-slate-600 hover:bg-slate-100'
                }`
              }
            >
              <Icon size={18} />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-slate-200 p-3">
          <div className="mb-2 px-2 text-xs text-slate-500">
            <p className="font-medium text-slate-700">{user?.full_name}</p>
            <p>{user?.role.replace('_', ' ')}</p>
          </div>
          <button
            onClick={logout}
            className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium text-slate-600 hover:bg-slate-100"
          >
            <LogOut size={18} />
            Log out
          </button>
        </div>
      </aside>

      <div className="flex flex-1 flex-col">
        {/* WHY a lightweight top bar only on mobile (md:hidden): the desktop
            sidebar already shows branding + user info, so repeating it in a
            top bar there would waste vertical space on smaller laptop
            screens. On mobile, this replaces the sidebar's header row. */}
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 md:hidden">
          <div className="flex items-center gap-2">
            <div className="rounded-lg bg-brand-500 p-1.5 text-white">
              <ChefHat size={18} />
            </div>
            <span className="font-semibold text-slate-900">Cloud Kitchen OMS</span>
          </div>
          <button onClick={logout} className="text-slate-500">
            <LogOut size={20} />
          </button>
        </header>

        <main className="flex-1 overflow-y-auto p-4 pb-20 md:p-8 md:pb-8">{children}</main>

        {/* WHY a bottom nav only on mobile (md:hidden): spec section 15
            explicitly calls for "Bottom navigation / mobile menu" on phones —
            thumb-reachable navigation matters far more on a phone than a
            sidebar that requires reaching to the edge of the screen. */}
        <nav className="fixed bottom-0 left-0 right-0 flex border-t border-slate-200 bg-white md:hidden">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `flex flex-1 flex-col items-center gap-0.5 py-2.5 text-[11px] font-medium ${
                  isActive ? 'text-brand-600' : 'text-slate-500'
                }`
              }
            >
              <Icon size={20} />
              {label}
            </NavLink>
          ))}
        </nav>
      </div>
    </div>
  )
}
