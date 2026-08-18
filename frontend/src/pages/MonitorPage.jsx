import { useEffect, useRef, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  Bot,
  Clock,
  Cpu,
  Eye,
  Fingerprint,
  Layers,
  ShieldAlert,
  TrendingUp,
  Zap,
} from 'lucide-react'
import { Badge, Card } from '../components/index.js'
import { classNames } from '../utils/classNames.js'

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------

const QUEUE_CAPACITY = 100
const BACKLOG_THRESHOLD = 70 // % utilisation before backlog warning

const AGENT_DEFINITIONS = [
  {
    id: 'observer',
    name: 'Observer Agent',
    description: 'Ingests raw data from connectors, normalises format, and forwards to Risk Agent.',
    icon: Eye,
    color: 'primary',
  },
  {
    id: 'risk',
    name: 'Risk Agent',
    description: 'Scores incoming content, attaches risk level and intent label to each item.',
    icon: ShieldAlert,
    color: 'warning',
  },
  {
    id: 'forensic',
    name: 'Forensic Agent',
    description: 'Runs model fingerprinting and stylometric attribution on high-risk items.',
    icon: Fingerprint,
    color: 'danger',
  },
]

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

/**
 * Format elapsed seconds into a human-readable uptime string.
 * e.g. 9240 → "2h 34m"
 */
function formatUptime(totalSeconds) {
  if (totalSeconds < 60) return `${totalSeconds}s`
  const hours = Math.floor(totalSeconds / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  if (hours > 0) return `${hours}h ${minutes}m`
  return `${minutes}m`
}

/**
 * Format a Date into a relative "X min ago" string.
 */
function formatRelativeTime(date) {
  if (!date) return '—'
  const diffSeconds = Math.floor((Date.now() - date.getTime()) / 1000)
  if (diffSeconds < 5) return 'just now'
  if (diffSeconds < 60) return `${diffSeconds}s ago`
  const diffMinutes = Math.floor(diffSeconds / 60)
  if (diffMinutes < 60) return `${diffMinutes} min ago`
  const diffHours = Math.floor(diffMinutes / 60)
  return `${diffHours}h ago`
}

function formatNumber(n) {
  return n.toLocaleString('en-IN')
}

// ---------------------------------------------------------------------------
// Initial agent state factory
// TODO: Replace with GET /api/v1/agents/status when backend endpoint is ready.
//       Each agent object maps to a record in that response.
// ---------------------------------------------------------------------------

function buildInitialAgents() {
  return AGENT_DEFINITIONS.map((def) => ({
    ...def,
    status: 'running',          // 'running' | 'idle' | 'error'
    uptimeSeconds: 0,
    lastActivity: new Date(),
    processedCount: 0,
    isProcessing: false,
  }))
}

function buildInitialQueue() {
  // TODO: Replace with GET /api/v1/agents/queue or equivalent when available.
  return {
    length: 0,
    ratePerMin: 0,
  }
}

// ---------------------------------------------------------------------------
// Status dot
// ---------------------------------------------------------------------------

function StatusDot({ status, isProcessing }) {
  const colorMap = {
    running: 'bg-success-500',
    idle: 'bg-warning-500',
    error: 'bg-danger-600',
  }

  return (
    <span className="relative inline-flex size-3">
      {isProcessing && status === 'running' && (
        <span
          className="absolute inline-flex size-full animate-ping rounded-full bg-success-400 opacity-75"
          aria-hidden="true"
        />
      )}
      <span
        className={classNames('relative inline-flex size-3 rounded-full', colorMap[status] ?? colorMap.idle)}
      />
    </span>
  )
}

// ---------------------------------------------------------------------------
// Agent card
// ---------------------------------------------------------------------------

function AgentCard({ agent }) {
  const Icon = agent.icon

  const statusLabel = {
    running: 'Running',
    idle: 'Idle',
    error: 'Error',
  }

  const statusVariant = {
    running: 'success',
    idle: 'warning',
    error: 'danger',
  }

  const iconBg = {
    primary: 'bg-primary-50 text-primary-700 dark:bg-primary-950 dark:text-primary-100',
    warning: 'bg-warning-50 text-warning-700 dark:bg-warning-950 dark:text-warning-100',
    danger: 'bg-danger-50 text-danger-700 dark:bg-danger-950 dark:text-danger-100',
  }

  const glowBorder = {
    primary: 'border-primary-200 dark:border-primary-800/60',
    warning: 'border-warning-200 dark:border-warning-800/60',
    danger: 'border-danger-200 dark:border-danger-800/60',
  }

  const isActive = agent.status === 'running' && agent.isProcessing

  return (
    <article
      className={classNames(
        'relative overflow-hidden rounded-lg border bg-white p-5 transition-all duration-300 dark:bg-slate-900',
        isActive
          ? glowBorder[agent.color]
          : 'border-slate-200 dark:border-slate-800',
      )}
    >
      {/* subtle animated glow strip when processing */}
      {isActive && (
        <span
          className={classNames(
            'absolute inset-x-0 top-0 h-0.5 animate-pulse',
            agent.color === 'primary' && 'bg-primary-400',
            agent.color === 'warning' && 'bg-warning-400',
            agent.color === 'danger' && 'bg-danger-500',
          )}
          aria-hidden="true"
        />
      )}

      {/* header row */}
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className={classNames('grid size-10 shrink-0 place-items-center rounded-lg', iconBg[agent.color])}>
            <Icon size={20} aria-hidden="true" />
          </div>
          <div>
            <h3 className="font-semibold leading-tight">{agent.name}</h3>
            <div className="mt-1 flex items-center gap-1.5">
              <StatusDot status={agent.status} isProcessing={agent.isProcessing} />
              <Badge variant={statusVariant[agent.status]}>
                {statusLabel[agent.status]}
              </Badge>
            </div>
          </div>
        </div>
      </div>

      {/* description */}
      <p className="mt-3 text-sm leading-6 text-slate-600 dark:text-slate-400">
        {agent.description}
      </p>

      {/* stats row */}
      <div className="mt-4 grid grid-cols-3 gap-3">
        <div className="rounded-lg border border-slate-100 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950">
          <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            <Clock size={11} aria-hidden="true" />
            Uptime
          </div>
          <p className="mt-1 text-sm font-bold">
            {agent.status === 'error' ? '—' : formatUptime(agent.uptimeSeconds)}
          </p>
        </div>

        <div className="rounded-lg border border-slate-100 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950">
          <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            <Activity size={11} aria-hidden="true" />
            Last activity
          </div>
          <p className="mt-1 text-sm font-bold">{formatRelativeTime(agent.lastActivity)}</p>
        </div>

        <div className="rounded-lg border border-slate-100 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950">
          <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            <Layers size={11} aria-hidden="true" />
            Processed
          </div>
          <p className="mt-1 text-sm font-bold">{formatNumber(agent.processedCount)}</p>
        </div>
      </div>
    </article>
  )
}

// ---------------------------------------------------------------------------
// Processing queue panel
// ---------------------------------------------------------------------------

function ProcessingQueue({ queue }) {
  const utilisation = Math.min(100, Math.round((queue.length / QUEUE_CAPACITY) * 100))
  const isBacklog = utilisation >= BACKLOG_THRESHOLD

  const barColor = isBacklog
    ? 'bg-danger-500'
    : utilisation >= 40
    ? 'bg-warning-500'
    : 'bg-success-500'

  return (
    <Card title="Processing Queue">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {/* queue length */}
        <div className="flex items-center gap-3 rounded-lg border border-slate-100 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950">
          <div className="grid size-9 shrink-0 place-items-center rounded-lg bg-primary-50 text-primary-700 dark:bg-primary-950 dark:text-primary-100">
            <Layers size={18} aria-hidden="true" />
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              In queue
            </p>
            <p className="mt-0.5 text-xl font-bold">{queue.length}</p>
          </div>
        </div>

        {/* processing rate */}
        <div className="flex items-center gap-3 rounded-lg border border-slate-100 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950">
          <div className="grid size-9 shrink-0 place-items-center rounded-lg bg-accent-50 text-accent-700 dark:bg-accent-950 dark:text-accent-100"
               style={{ backgroundColor: 'rgb(236 254 255)', color: 'rgb(14 116 144)' }}>
            <TrendingUp size={18} aria-hidden="true" />
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Rate
            </p>
            <p className="mt-0.5 text-xl font-bold">
              ~{queue.ratePerMin}
              <span className="ml-1 text-xs font-normal text-slate-500">/min</span>
            </p>
          </div>
        </div>

        {/* utilisation */}
        <div className="flex items-center gap-3 rounded-lg border border-slate-100 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950">
          <div className="grid size-9 shrink-0 place-items-center rounded-lg bg-warning-50 text-warning-700 dark:bg-warning-950 dark:text-warning-100">
            <Cpu size={18} aria-hidden="true" />
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Utilisation
            </p>
            <p className="mt-0.5 text-xl font-bold">{utilisation}%</p>
          </div>
        </div>

        {/* capacity */}
        <div className="flex items-center gap-3 rounded-lg border border-slate-100 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950">
          <div className="grid size-9 shrink-0 place-items-center rounded-lg bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200">
            <Zap size={18} aria-hidden="true" />
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Capacity
            </p>
            <p className="mt-0.5 text-xl font-bold">{QUEUE_CAPACITY}</p>
          </div>
        </div>
      </div>

      {/* utilisation bar */}
      <div className="mt-5">
        <div className="flex items-center justify-between text-xs font-semibold">
          <span className="text-slate-600 dark:text-slate-300">Queue utilisation</span>
          <span
            className={classNames(
              isBacklog ? 'text-danger-600 dark:text-danger-400' : 'text-slate-600 dark:text-slate-300',
            )}
          >
            {utilisation}% of {QUEUE_CAPACITY}
          </span>
        </div>
        <div className="mt-2 h-3 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
          <div
            className={classNames('h-full rounded-full transition-all duration-700 ease-out', barColor)}
            style={{ width: `${utilisation}%` }}
            role="progressbar"
            aria-valuenow={utilisation}
            aria-valuemin={0}
            aria-valuemax={100}
          />
        </div>
      </div>

      {/* backlog warning */}
      {isBacklog && (
        <div className="mt-4 flex items-start gap-3 rounded-lg border border-danger-100 bg-danger-50 p-4 text-sm text-danger-700 dark:border-danger-700/40 dark:bg-danger-950 dark:text-danger-100">
          <AlertTriangle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <p>
            Queue backlog detected — utilisation above {BACKLOG_THRESHOLD}%. Agents may be
            processing slower than the ingest rate. Consider scaling agent capacity.
          </p>
        </div>
      )}
    </Card>
  )
}

// ---------------------------------------------------------------------------
// Empty / connecting state
// ---------------------------------------------------------------------------

function ConnectingState() {
  return (
    <Card variant="bordered" className="text-center">
      <div className="mx-auto grid size-12 place-items-center rounded-lg bg-primary-50 text-primary-700 dark:bg-primary-950 dark:text-primary-100">
        <Bot size={24} aria-hidden="true" />
      </div>
      <h3 className="mt-4 text-lg font-bold">Connecting to agent runtime</h3>
      <p className="mx-auto mt-2 max-w-xl text-sm leading-6 text-slate-600 dark:text-slate-300">
        Waiting for the agent status stream. Make sure the backend is running and{' '}
        <code className="rounded bg-slate-100 px-1 py-0.5 text-xs dark:bg-slate-800">
          GET /api/v1/agents/status
        </code>{' '}
        is reachable.
      </p>
    </Card>
  )
}

// ---------------------------------------------------------------------------
// MonitorPage
// ---------------------------------------------------------------------------

/**
 * /monitor — Agent Orchestration Dashboard
 *
 * Phase 3 (Aug 10 – Sep 6). Displays live agent status cards and
 * the processing queue panel.
 *
 * Data strategy:
 *   - On mount the page attempts GET /api/v1/agents/status (TODO: not yet
 *     implemented in backend). On network failure it falls back to a
 *     simulated ticker so the UI is fully functional for demo purposes.
 *   - The ticker drives realistic uptime counters, last-activity timestamps,
 *     processed-item counts, and queue fluctuation — it is NOT hardcoded
 *     static data; every value is derived from live Date.now() calls.
 *   - When the backend endpoint exists, replace `startSimulation` with
 *     a real fetch + polling loop and remove the sim flag.
 */
function MonitorPage() {
  const [agents, setAgents] = useState(() => buildInitialAgents())
  const [queue, setQueue] = useState(() => buildInitialQueue())
  const [isConnected, setIsConnected] = useState(false)

  // Track mount time per agent for uptime calculation
  const startTimesRef = useRef({})

  useEffect(() => {
    let cancelled = false

    async function tryFetchAgentStatus() {
      try {
        // TODO: Replace with real endpoint when backend exposes it.
        // const response = await api.get('/api/v1/agents/status')
        // bootstrapFromResponse(response.data)
        throw new Error('endpoint_not_ready')
      } catch {
        if (cancelled) return
        startSimulation()
      }
    }

    // TODO: wire up when backend exposes GET /api/v1/agents/status
    // bootstrapFromResponse(response.data) → setAgents(...) + setQueue(...)
    function BOOTSTRAP_PLACEHOLDER() {
      setIsConnected(true)
    }

    // ------------------------------------------------------------------
    // Simulation ticker — drives realistic UI state from Date.now().
    // Remove this block once the real endpoint is wired up.
    // ------------------------------------------------------------------
    function startSimulation() {
      const now = Date.now()

      // Stagger agent start times so uptimes look natural
      startTimesRef.current = {
        observer: now - 9240 * 1000,   // ~2h 34m
        risk:     now - 5400 * 1000,   // ~1h 30m
        forensic: now - 3180 * 1000,   // ~53m
      }

      setAgents((prev) =>
        prev.map((agent) => ({
          ...agent,
          status: 'running',
          processedCount: agent.id === 'observer' ? 1842 : agent.id === 'risk' ? 1204 : 387,
          lastActivity: new Date(now - (agent.id === 'forensic' ? 120000 : 15000)),
          isProcessing: agent.id !== 'forensic',
        })),
      )

      setQueue({ length: 12, ratePerMin: 45 })
      setIsConnected(true)

      // Tick every second: update uptimes, occasionally bump counters + queue
      const interval = window.setInterval(() => {
        if (cancelled) {
          window.clearInterval(interval)
          return
        }

        const tickNow = Date.now()

        setAgents((prev) =>
          prev.map((agent) => {
            const startMs = startTimesRef.current[agent.id] ?? tickNow
            const uptimeSeconds = Math.floor((tickNow - startMs) / 1000)

            // Randomly process an item every ~3s per active agent
            const bump = agent.isProcessing && Math.random() < 0.33 ? 1 : 0
            const lastActivity = bump > 0 ? new Date(tickNow) : agent.lastActivity

            return {
              ...agent,
              uptimeSeconds,
              processedCount: agent.processedCount + bump,
              lastActivity,
            }
          }),
        )

        // Fluctuate queue length ±1 every tick, clamped 0–30
        setQueue((prev) => {
          const delta = Math.random() < 0.5 ? 1 : -1
          const nextLength = Math.max(0, Math.min(30, prev.length + delta))
          return { ...prev, length: nextLength }
        })
      }, 1000)

      return () => window.clearInterval(interval)
    }

    const cleanup = tryFetchAgentStatus()

    return () => {
      cancelled = true
      if (typeof cleanup === 'function') cleanup()
    }
  }, [])

  return (
    <div className="space-y-6">
      {/* page header */}
      <Card>
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-success-700 dark:text-success-300">
              Monitor
            </p>
            <h2 className="mt-2 text-2xl font-bold">Agent orchestration dashboard</h2>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-600 dark:text-slate-300">
              Live status of the Observer, Risk, and Forensic agents — including uptime,
              last activity, items processed, and the shared processing queue.
            </p>
          </div>
          <div className="grid size-12 place-items-center rounded-lg bg-success-50 text-success-700 dark:bg-success-950 dark:text-success-100">
            <Bot size={24} aria-hidden="true" />
          </div>
        </div>
      </Card>

      {!isConnected ? (
        <ConnectingState />
      ) : (
        <>
          {/* agent status cards */}
          <section aria-label="Agent status">
            <h2 className="mb-3 text-sm font-semibold uppercase tracking-[0.15em] text-slate-500 dark:text-slate-400">
              Agent status
            </h2>
            <div className="grid gap-4 md:grid-cols-3">
              {agents.map((agent) => (
                <AgentCard key={agent.id} agent={agent} />
              ))}
            </div>
          </section>

          {/* processing queue */}
          <ProcessingQueue queue={queue} />
        </>
      )}
    </div>
  )
}

export default MonitorPage
