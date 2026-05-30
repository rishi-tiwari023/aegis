import { Card } from '../components/index.js'

function AnalyzePage() {
  return (
    <Card>
      <p className="text-sm font-semibold uppercase tracking-[0.18em] text-accent-700 dark:text-accent-300">
        Analyze
      </p>
      <h2 className="mt-2 text-2xl font-bold">Text analysis page</h2>
      <p className="mt-3 text-sm text-slate-600 dark:text-slate-300">
        Placeholder for suspicious text analysis, risk scoring, and XAI output.
      </p>
    </Card>
  )
}

export default AnalyzePage
