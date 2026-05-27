import { NavLink, Route, Routes } from 'react-router-dom'
import { Activity, BarChart3, Bot, FileCheck2, Home, Search } from 'lucide-react'
import AnalyzePage from './pages/AnalyzePage.jsx'
import DashboardPage from './pages/DashboardPage.jsx'
import HomePage from './pages/HomePage.jsx'
import MonitorPage from './pages/MonitorPage.jsx'
import VerifyPage from './pages/VerifyPage.jsx'

const navItems = [
  { to: '/', label: 'Home', icon: Home },
  { to: '/analyze', label: 'Analyze', icon: Search },
  { to: '/verify', label: 'Verify', icon: FileCheck2 },
  { to: '/monitor', label: 'Monitor', icon: Bot },
  { to: '/dashboard', label: 'Dashboard', icon: BarChart3 },
]

function App() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-950 antialiased dark:bg-slate-950 dark:text-slate-100">
      <div className="flex min-h-screen">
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
            {navItems.map((item) => (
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

        <main className="flex-1">
          <header className="border-b border-slate-200 bg-white/85 px-5 py-4 backdrop-blur dark:border-slate-800 dark:bg-slate-900/85">
            <div className="mx-auto flex max-w-6xl items-center justify-between">
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.2em] text-accent-700 dark:text-accent-300">
                  Foundation
                </p>
                <h2 className="text-xl font-bold">Frontend Boilerplate</h2>
              </div>
              <span className="rounded-md border border-success-100 bg-success-50 px-3 py-1 text-xs font-semibold text-success-700 dark:border-success-700/40 dark:bg-success-950 dark:text-success-100">
                Phase 0
              </span>
            </div>
          </header>

          <section className="mx-auto max-w-6xl px-5 py-8">
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/analyze" element={<AnalyzePage />} />
              <Route path="/verify" element={<VerifyPage />} />
              <Route path="/monitor" element={<MonitorPage />} />
              <Route path="/dashboard" element={<DashboardPage />} />
            </Routes>
          </section>
        </main>
      </div>
    </div>
  )
}

export default App
