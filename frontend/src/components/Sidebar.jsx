import { Activity, X } from 'lucide-react'
import { NavLink } from 'react-router-dom'
import { classNames } from '../utils/classNames.js'
import { useAlertStore } from '../hooks/useAlertStore.jsx'
import Button from './Button.jsx'

function Brand({ compact = false }) {
  return (
    <div className={classNames('mb-8 flex items-center gap-3 px-2', compact && 'justify-center px-0 lg:justify-start lg:px-2')}>
      <div className="grid size-10 shrink-0 place-items-center rounded-lg bg-primary-600 text-white">
        <Activity size={21} strokeWidth={2.4} />
      </div>
      <div className={classNames(compact && 'hidden lg:block')}>
        <p className="text-sm font-semibold tracking-wide text-slate-500 dark:text-slate-400">AEGIS</p>
        <h1 className="text-lg font-bold leading-tight">Threat UI</h1>
      </div>
    </div>
  )
}

function NavBadge({ count, compact }) {
  if (!count) return null
  return (
    <span
      className={classNames(
        'inline-flex items-center justify-center rounded-full bg-danger-600 text-white',
        compact
          ? 'absolute -right-1 -top-1 size-4 text-[9px] font-bold lg:static lg:ml-auto lg:size-auto lg:rounded-md lg:px-1.5 lg:py-0.5 lg:text-[10px]'
          : 'ml-auto min-w-[1.25rem] rounded-md px-1.5 py-0.5 text-[10px] font-bold',
      )}
      aria-label={`${count} unacknowledged critical alert${count === 1 ? '' : 's'}`}
    >
      {count > 99 ? '99+' : count}
    </span>
  )
}

function SidebarContent({ compact = false, items, onNavigate, showBrand = true }) {
  const { clearBadge, criticalCount } = useAlertStore()

  return (
    <>
      {showBrand && <Brand compact={compact} />}
      <nav className="space-y-1">
        {items.map((item) => {
          const isMonitor = item.to === '/monitor'
          const badgeCount = isMonitor ? criticalCount : 0

          return (
            <NavLink
              key={item.to}
              onClick={() => {
                if (isMonitor) clearBadge()
                if (onNavigate) onNavigate()
              }}
              end={item.to === '/'}
              to={item.to}
              className={({ isActive }) =>
                [
                  'relative flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition',
                  compact && 'justify-center px-0 lg:justify-start lg:px-3',
                  isActive
                    ? 'bg-primary-50 text-primary-700 dark:bg-primary-950 dark:text-primary-200'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-950 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white',
                ].join(' ')
              }
              title={compact ? item.label : undefined}
            >
              <item.icon className="shrink-0" size={18} />
              <span className={classNames(compact && 'sr-only lg:not-sr-only')}>{item.label}</span>
              <NavBadge count={badgeCount} compact={compact} />
            </NavLink>
          )
        })}
      </nav>
    </>
  )
}

function Sidebar({ isMobile = false, items, onClose, open = false }) {
  if (isMobile) {
    return (
      <div className={classNames('fixed inset-0 z-50 md:hidden', !open && 'pointer-events-none')}>
        <div
          className={classNames(
            'absolute inset-0 bg-slate-950/55 transition-opacity',
            open ? 'opacity-100' : 'opacity-0',
          )}
          onClick={onClose}
        />
        <aside
          className={classNames(
            'absolute inset-y-0 left-0 w-72 border-r border-slate-200 bg-white px-4 py-5 shadow-panel transition-transform dark:border-slate-800 dark:bg-slate-900',
            open ? 'translate-x-0' : '-translate-x-full',
          )}
        >
          <div className="mb-4 flex items-center justify-between">
            <Brand />
            <Button aria-label="Close navigation" className="size-9 px-0 py-0" onClick={onClose} variant="ghost">
              <X size={18} />
            </Button>
          </div>
          <SidebarContent items={items} onNavigate={onClose} showBrand={false} />
        </aside>
      </div>
    )
  }

  return (
    <aside className="fixed inset-y-0 left-0 z-40 hidden w-20 border-r border-slate-200 bg-white px-3 py-5 dark:border-slate-800 dark:bg-slate-900 md:block lg:w-64 lg:px-4">
      <SidebarContent compact items={items} />
    </aside>
  )
}

export default Sidebar
