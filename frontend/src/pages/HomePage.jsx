import { Card } from '../components/index.js'

function HomePage() {
  return (
    <Card>
      <p className="text-sm font-semibold uppercase tracking-[0.18em] text-primary-600 dark:text-primary-300">
        Home
      </p>
      <h2 className="mt-2 text-2xl font-bold">AEGIS frontend shell</h2>
      <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-600 dark:text-slate-300">
        Routing, design tokens, TailwindCSS, and the React foundation are ready for the next
        phase of implementation.
      </p>
    </Card>
  )
}

export default HomePage
