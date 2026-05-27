function DashboardPage() {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-6 shadow-panel dark:border-slate-800 dark:bg-slate-900">
      <p className="text-sm font-semibold uppercase tracking-[0.18em] text-danger-600 dark:text-danger-500">
        Dashboard
      </p>
      <h2 className="mt-2 text-2xl font-bold">Threat intelligence dashboard</h2>
      <p className="mt-3 text-sm text-slate-600 dark:text-slate-300">
        Placeholder for threat feeds, aggregate risk stats, heatmaps, and temporal trends.
      </p>
    </div>
  )
}

export default DashboardPage
