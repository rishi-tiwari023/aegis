import { RefreshCw, TriangleAlert } from 'lucide-react'
import Button from './Button.jsx'

function SomethingWentWrong({ onRetry }) {
  return (
    <main className="grid min-h-screen place-items-center bg-slate-50 px-4 py-12 text-slate-950 dark:bg-slate-950 dark:text-slate-100">
      <section className="w-full max-w-md text-center">
        <div className="mx-auto grid size-14 place-items-center rounded-lg bg-danger-50 text-danger-700 dark:bg-danger-950 dark:text-danger-200">
          <TriangleAlert aria-hidden="true" size={28} />
        </div>
        <h1 className="mt-5 text-2xl font-bold">Something went wrong</h1>
        <p className="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-400">
          The request could not be completed. Try again in a moment.
        </p>
        <Button className="mt-6" onClick={onRetry}>
          <RefreshCw aria-hidden="true" size={16} />
          Try again
        </Button>
      </section>
    </main>
  )
}

export default SomethingWentWrong