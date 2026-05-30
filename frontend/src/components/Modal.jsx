import { X } from 'lucide-react'
import Button from './Button.jsx'

function Modal({ actions, children, isOpen, onClose, title }) {
  if (!isOpen) {
    return null
  }

  return (
    <div
      aria-modal="true"
      className="fixed inset-0 z-50 grid place-items-center bg-slate-950/55 px-4 py-6"
      onClick={onClose}
      role="dialog"
    >
      <div
        className="w-full max-w-lg rounded-lg border border-slate-200 bg-white p-5 shadow-panel dark:border-slate-800 dark:bg-slate-900"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-center justify-between gap-4">
          <h2 className="text-lg font-bold">{title}</h2>
          <Button aria-label="Close modal" className="size-9 px-0 py-0" onClick={onClose} variant="ghost">
            <X size={18} />
          </Button>
        </div>
        <div className="mt-4 text-sm leading-6 text-slate-600 dark:text-slate-300">{children}</div>
        {actions && <div className="mt-5 flex justify-end gap-3">{actions}</div>}
      </div>
    </div>
  )
}

export default Modal
