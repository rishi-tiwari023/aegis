import { Card } from '../components/index.js'

function DashboardPage() {
  return (
    <Card>
      <p className="text-sm font-semibold uppercase tracking-[0.18em] text-danger-600 dark:text-danger-500">
        Dashboard
      </p>
      <h2 className="mt-2 text-2xl font-bold">Threat intelligence dashboard</h2>
      <p className="mt-3 text-sm text-slate-600 dark:text-slate-300">
        Placeholder for threat feeds, aggregate risk stats, heatmaps, and temporal trends.
      </p>
    </Card>
  )
}

export default DashboardPage
