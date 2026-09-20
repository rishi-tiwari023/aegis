import { LogOut, Menu, Moon, Sun } from 'lucide-react'
import { NavLink } from 'react-router-dom'
import Badge from './Badge.jsx'
import Button from './Button.jsx'

function Navbar({ isDarkMode, items, onLogout, onOpenMenu, onToggleDarkMode }) {
  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/85 px-4 py-4 backdrop-blur dark:border-slate-800 dark:bg-slate-900/85 sm:px-5">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-accent-700 dark:text-accent-300">
            AEGIS Platform
          </p>
          <h2 className="text-xl font-bold">Threat Intelligence</h2>
        </div>

        <nav className="hidden items-center gap-1 md:flex lg:hidden">
          {items.map((item) => (
            <NavLink
              className={({ isActive }) =>
                [
                  'rounded-lg px-3 py-2 text-sm font-medium',
                  isActive
                    ? 'bg-primary-50 text-primary-700 dark:bg-primary-950 dark:text-primary-200'
                    : 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800',
                ].join(' ')
              }
              key={item.to}
              end={item.to === '/'}
              to={item.to}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          <Badge variant="primary">AEGIS</Badge>
          <Button
            aria-label="Toggle dark mode"
            className="size-10 px-0 py-0"
            onClick={onToggleDarkMode}
            variant="ghost"
          >
            {isDarkMode ? <Sun size={18} /> : <Moon size={18} />}
          </Button>
          <Button aria-label="Sign out" className="h-10 px-2 sm:px-3" onClick={onLogout} variant="ghost">
            <LogOut size={18} />
            <span className="hidden sm:inline">Sign out</span>
          </Button>
          <Button
            aria-label="Open navigation"
            className="size-10 px-0 py-0 md:hidden"
            onClick={onOpenMenu}
            variant="ghost"
          >
            <Menu size={20} />
          </Button>
        </div>
      </div>
    </header>
  )
}

export default Navbar
