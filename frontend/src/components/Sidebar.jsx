import { Activity } from 'lucide-react'
import { NavLink } from 'react-router-dom'

function Sidebar({ items }) {
  return (
    <aside className="hidden w-64 border-r border-slate-200 bg-white px-4 py-5 dark:border-slate-800 dark:bg-slate-900 lg:block">
      <div className="mb-8 flex items-center gap-3 px-2">
        <div className="grid size-10 place-items-center rounded-lg bg-primary-600 text-white">
          <Activity size={21} strokeWidth={2.4} />
        </div>
        <div>
          <p className="text-sm font-semibold tracking-wide text-slate-500 dark:text-slate-400">
            AEGIS
          </p>
          <h1 className="text-lg font-bold leading-tight">Threat UI</h1>
        </div>
      </div>

      <nav className="space-y-1">
        {items.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              [
                'flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition',
                isActive
                  ? 'bg-primary-50 text-primary-700 dark:bg-primary-950 dark:text-primary-200'
                  : 'text-slate-600 hover:bg-slate-100 hover:text-slate-950 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white',
              ].join(' ')
            }
          >
            <item.icon size={18} />
            {item.label}
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}

export default Sidebar
