import { useEffect, useState } from 'react'
import { Route, Routes } from 'react-router-dom'
import { BarChart3, Bot, FileCheck2, Home, Search, ShieldAlert, X } from 'lucide-react'
import { Navbar, Sidebar } from './components/index.js'
import { AlertStoreProvider, useAlertStore } from './hooks/useAlertStore.jsx'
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

// ---------------------------------------------------------------------------
// Toast container — critical alert toasts, auto-dismiss after 10 s
// ---------------------------------------------------------------------------

function ToastContainer() {
  const { dismissToast, toasts } = useAlertStore()

  if (toasts.length === 0) return null

  return (
    <div
      aria-live="assertive"
      className="pointer-events-none fixed bottom-4 right-4 z-[100] flex flex-col gap-2"
    >
      {toasts.map((toast) => (
        <div
          key={toast.id}
          className="pointer-events-auto flex w-80 items-start gap-3 rounded-lg border border-danger-100 bg-danger-50 p-3 shadow-panel dark:border-danger-700/40 dark:bg-danger-950"
          role="alert"
        >
          <ShieldAlert className="mt-0.5 size-4 shrink-0 text-danger-600 dark:text-danger-400" aria-hidden="true" />
          <p className="flex-1 text-sm font-medium text-danger-700 dark:text-danger-100">{toast.message}</p>
          <button
            type="button"
            aria-label="Dismiss alert"
            onClick={() => dismissToast(toast.id)}
            className="shrink-0 text-danger-500 hover:text-danger-700 dark:text-danger-400 dark:hover:text-danger-200"
          >
            <X size={14} />
          </button>
        </div>
      ))}
    </div>
  )
}

// ---------------------------------------------------------------------------
// AppShell — layout shell; needs AlertStoreProvider above it
// ---------------------------------------------------------------------------

function AppShell() {
  const [isMobileNavOpen, setIsMobileNavOpen] = useState(false)
  const [isDarkMode, setIsDarkMode] = useState(() => {
    const storedTheme = localStorage.getItem('aegis-theme')
    if (storedTheme) return storedTheme === 'dark'
    return window.matchMedia('(prefers-color-scheme: dark)').matches
  })

  useEffect(() => {
    document.documentElement.classList.toggle('dark', isDarkMode)
    localStorage.setItem('aegis-theme', isDarkMode ? 'dark' : 'light')
  }, [isDarkMode])

  return (
    <div className="min-h-screen bg-slate-50 text-slate-950 antialiased dark:bg-slate-950 dark:text-slate-100">
      <Sidebar items={navItems} />
      <Sidebar isMobile items={navItems} onClose={() => setIsMobileNavOpen(false)} open={isMobileNavOpen} />

      <main className="min-h-screen md:ml-20 lg:ml-64">
        <Navbar
          isDarkMode={isDarkMode}
          items={navItems}
          onOpenMenu={() => setIsMobileNavOpen(true)}
          onToggleDarkMode={() => setIsDarkMode((value) => !value)}
        />

        <section className="mx-auto max-w-6xl px-4 py-6 sm:px-5 lg:px-8">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/analyze" element={<AnalyzePage />} />
            <Route path="/verify" element={<VerifyPage />} />
            <Route path="/monitor" element={<MonitorPage />} />
            <Route path="/dashboard" element={<DashboardPage />} />
          </Routes>
        </section>
      </main>

      <ToastContainer />
    </div>
  )
}

// ---------------------------------------------------------------------------
// App root — wraps everything in AlertStoreProvider
// ---------------------------------------------------------------------------

function App() {
  return (
    <AlertStoreProvider>
      <AppShell />
    </AlertStoreProvider>
  )
}

export default App
