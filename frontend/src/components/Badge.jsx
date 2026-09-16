import { classNames } from '../utils/classNames.js'

const variants = {
  neutral: 'border-slate-200 bg-slate-100 text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200',
  success:
    'border-success-100 bg-success-50 text-success-700 dark:border-success-700/40 dark:bg-success-950 dark:text-success-100',
  warning:
    'border-warning-100 bg-warning-50 text-warning-700 dark:border-warning-700/40 dark:bg-warning-950 dark:text-warning-100',
  danger:
    'border-danger-100 bg-danger-50 text-danger-700 dark:border-danger-700/40 dark:bg-danger-950 dark:text-danger-100',
  primary:
    'border-primary-100 bg-primary-50 text-primary-700 dark:border-primary-700/40 dark:bg-primary-950 dark:text-primary-100',
}

function Badge({ children, className = '', variant = 'neutral' }) {
  return (
    <span
      className={classNames(
        'inline-flex items-center rounded-md border px-2.5 py-1 text-xs font-semibold uppercase leading-none',
        variants[variant],
        className,
      )}
    >
      {children}
    </span>
  )
}

export default Badge
