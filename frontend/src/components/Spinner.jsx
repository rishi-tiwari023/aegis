import { Loader2 } from 'lucide-react'
import { classNames } from '../utils/classNames.js'

function Spinner({ className = '', label = 'Loading' }) {
  return (
    <span className="inline-flex items-center gap-2 text-sm font-medium text-slate-600 dark:text-slate-300">
      <Loader2 className={classNames('size-5 animate-spin text-primary-600', className)} aria-hidden="true" />
      <span>{label}</span>
    </span>
  )
}

export default Spinner
