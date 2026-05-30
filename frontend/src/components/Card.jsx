import { classNames } from '../utils/classNames.js'

const variants = {
  bordered: 'border border-slate-200 dark:border-slate-800',
  elevated: 'border border-slate-200 shadow-panel dark:border-slate-800',
}

function Card({ children, className = '', footer, title, variant = 'elevated' }) {
  return (
    <section
      className={classNames(
        'rounded-lg bg-white p-6 dark:bg-slate-900',
        variants[variant],
        className,
      )}
    >
      {title && <h2 className="text-2xl font-bold">{title}</h2>}
      <div className={title ? 'mt-3' : ''}>{children}</div>
      {footer && (
        <div className="mt-5 border-t border-slate-200 pt-4 dark:border-slate-800">{footer}</div>
      )}
    </section>
  )
}

export default Card
