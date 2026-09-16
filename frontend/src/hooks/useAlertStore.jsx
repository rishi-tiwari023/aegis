import { createContext, useCallback, useContext, useReducer } from 'react'

// ---------------------------------------------------------------------------
// Alert store — shared state for critical alert badge count and toast queue.
// Consumed by MonitorPage (writes) and Sidebar/Navbar (reads badge count).
// ---------------------------------------------------------------------------

const AlertStoreContext = createContext(null)

const TOAST_TTL_MS = 10_000 // auto-dismiss after 10 s

function reducer(state, action) {
  switch (action.type) {
    case 'ADD_TOAST': {
      return { ...state, toasts: [...state.toasts, action.toast] }
    }
    case 'DISMISS_TOAST': {
      return { ...state, toasts: state.toasts.filter((t) => t.id !== action.id) }
    }
    case 'INCREMENT_BADGE': {
      return { ...state, criticalCount: state.criticalCount + action.amount }
    }
    case 'CLEAR_BADGE': {
      return { ...state, criticalCount: 0 }
    }
    default:
      return state
  }
}

const initialState = { criticalCount: 0, toasts: [] }

export function AlertStoreProvider({ children }) {
  const [state, dispatch] = useReducer(reducer, initialState)

  const pushCritical = useCallback((message) => {
    const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`
    dispatch({ type: 'INCREMENT_BADGE', amount: 1 })
    dispatch({ type: 'ADD_TOAST', toast: { id, message, severity: 'critical' } })
    window.setTimeout(() => dispatch({ type: 'DISMISS_TOAST', id }), TOAST_TTL_MS)
  }, [])

  const dismissToast = useCallback((id) => {
    dispatch({ type: 'DISMISS_TOAST', id })
  }, [])

  const clearBadge = useCallback(() => {
    dispatch({ type: 'CLEAR_BADGE' })
  }, [])

  return (
    <AlertStoreContext.Provider value={{ ...state, clearBadge, dismissToast, pushCritical }}>
      {children}
    </AlertStoreContext.Provider>
  )
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAlertStore() {
  const ctx = useContext(AlertStoreContext)
  if (!ctx) throw new Error('useAlertStore must be used inside AlertStoreProvider')
  return ctx
}
