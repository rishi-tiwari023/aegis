import { classNames } from '../utils/classNames.js'

function Input({
  as = 'input',
  className = '',
  error,
  helperText,
  id,
  label,
  rows = 4,
  ...props
}) {
  const Component = as === 'textarea' ? 'textarea' : 'input'
  const describedBy = error ? `${id}-error` : helperText ? `${id}-helper` : undefined

  return (
    <div className="space-y-2">
      {label && (
        <label className="block text-sm font-semibold text-slate-800 dark:text-slate-100" htmlFor={id}>
          {label}
        </label>
      )}
      <Component
        aria-describedby={describedBy}
        aria-invalid={Boolean(error)}
        className={classNames(
          'w-full rounded-lg border bg-white px-3 py-2 text-sm text-slate-950 shadow-sm outline-none transition placeholder:text-slate-400 focus:border-primary-500 focus:ring-2 focus:ring-primary-100 dark:bg-slate-950 dark:text-slate-100 dark:placeholder:text-slate-500 dark:focus:ring-primary-900',
          error ? 'border-danger-500' : 'border-slate-300 dark:border-slate-700',
          Component === 'textarea' ? 'min-h-28 resize-y' : 'min-h-10',
          className,
        )}
        id={id}
        rows={Component === 'textarea' ? rows : undefined}
        {...props}
      />
      {helperText && !error && (
        <p className="text-xs text-slate-500 dark:text-slate-400" id={`${id}-helper`}>
          {helperText}
        </p>
      )}
      {error && (
        <p className="text-xs font-medium text-danger-600 dark:text-danger-500" id={`${id}-error`}>
          {error}
        </p>
      )}
    </div>
  )
}

export default Input
