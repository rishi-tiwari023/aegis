import { Card } from '../components/index.js'

function MonitorPage() {
  return (
    <Card>
      <p className="text-sm font-semibold uppercase tracking-[0.18em] text-success-700 dark:text-success-300">
        Monitor
      </p>
      <h2 className="mt-2 text-2xl font-bold">Agent monitoring page</h2>
      <p className="mt-3 text-sm text-slate-600 dark:text-slate-300">
        Placeholder for agent status, processing queues, logs, and live alert streams.
      </p>
    </Card>
  )
}

export default MonitorPage
