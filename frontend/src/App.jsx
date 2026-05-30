import { useEffect, useState } from 'react'
import { Route, Routes } from 'react-router-dom'
import { BarChart3, Bot, FileCheck2, Home, Search } from 'lucide-react'
import { Navbar, Sidebar } from './components/index.js'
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
  const [isDarkMode, setIsDarkMode] = useState(() => {
    const storedTheme = localStorage.getItem('aegis-theme')

    if (storedTheme) {
      return storedTheme === 'dark'
    }

    return window.matchMedia('(prefers-color-scheme: dark)').matches
  })

  useEffect(() => {
    document.documentElement.classList.toggle('dark', isDarkMode)
    localStorage.setItem('aegis-theme', isDarkMode ? 'dark' : 'light')
  }, [isDarkMode])

  return (
    <div className="min-h-screen bg-slate-50 text-slate-950 antialiased dark:bg-slate-950 dark:text-slate-100">
      <div className="flex min-h-screen">
        <Sidebar items={navItems} />

        <main className="flex-1">
          <Navbar
            isDarkMode={isDarkMode}
            items={navItems}
            onToggleDarkMode={() => setIsDarkMode((value) => !value)}
          />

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
