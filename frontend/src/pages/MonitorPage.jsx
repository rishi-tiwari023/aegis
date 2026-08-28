import { useCallback, useEffect, useRef, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  Bot,
  CheckCircle2,
  ChevronDown,
  Clock,
  Cpu,
  Eye,
  Fingerprint,
  Info,
  Layers,
  PauseCircle,
  PlayCircle,
  Radio,
  ShieldAlert,
  TrendingUp,
  Wifi,
  WifiOff,
  Zap,
} from 'lucide-react'
import { Badge, Card } from '../components/index.js'
import { classNames } from '../utils/classNames.js'

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------

const QUEUE_CAPACITY = 100
const BACKLOG_THRESHOLD = 70        // % utilisation before backlog warning
const LOG_MAX_ENTRIES = 200         // cap in-memory log length
const WS_URL = `${window.location.protocol === 'https:' ? 'wss' : 'ws'}://${window.location.hostname}:8000/ws/alerts`
const WS_MAX_BACKOFF_MS = 30_000    // cap reconnect delay at 30 s
const SIM_LOG_INTERVAL_MS = 3_500   // new simulated log entry every ~3.5 s

// ---------------------------------------------------------------------------
// Agent definitions (static metadata)
// ---------------------------------------------------------------------------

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

// Severity levels used in activity log
const SEVERITY = { info: 'info', warning: 'warning', critical: 'critical' }

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function formatUptime(totalSeconds) {
  if (totalSeconds < 60) return `${totalSeconds}s`
  const hours = Math.floor(totalSeconds / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  if (hours > 0) return `${hours}h ${minutes}m`
  return `${minutes}m`
}

function formatRelativeTime(date) {
  if (!date) return '—'
  const diffSeconds = Math.floor((Date.now() - date.getTime()) / 1000)
  if (diffSeconds < 5) return 'just now'
  if (diffSeconds < 60) return `${diffSeconds}s ago`
  const diffMinutes = Math.floor(diffSeconds / 60)
  if (diffMinutes < 60) return `${diffMinutes} min ago`
  return `${Math.floor(diffMinutes / 60)}h ago`
}

function formatTimestamp(date) {
  return date.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

function formatNumber(n) {
  return n.toLocaleString('en-IN')
}

/** Create a single activity log entry object. */
function makeLogEntry({ agentId, agentName, action, details, severity = SEVERITY.info }) {
  return {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    timestamp: new Date(),
    agentId,
    agentName,
    action,
    details,
    severity,
  }
}

// ---------------------------------------------------------------------------
// Simulation data — log templates per agent
// ---------------------------------------------------------------------------

const SIM_TEMPLATES = {
  observer: [
    { action: 'INGEST', details: 'Received 3 items from JSON feed connector', severity: SEVERITY.info },
    { action: 'INGEST', details: 'Telegram message batch normalised (7 items)', severity: SEVERITY.info },
    { action: 'INGEST', details: 'Twitter scrape returned 12 new posts', severity: SEVERITY.info },
    { action: 'WARN',   details: 'Connector timeout — retrying JSON feed', severity: SEVERITY.warning },
    { action: 'INGEST', details: 'Email connector delivered 2 flagged messages', severity: SEVERITY.info },
  ],
  risk: [
    { action: 'SCORE',  details: 'Text scored 0.82 — routed to Forensic Agent', severity: SEVERITY.warning },
    { action: 'SCORE',  details: 'Batch of 5 items scored SAFE (avg 0.14)', severity: SEVERITY.info },
    { action: 'SCORE',  details: 'High-entropy text detected, risk 0.91', severity: SEVERITY.critical },
    { action: 'LABEL',  details: 'Intent classified as PHISHING (conf 0.87)', severity: SEVERITY.warning },
    { action: 'SCORE',  details: '14 items processed — queue cleared', severity: SEVERITY.info },
  ],
  forensic: [
    { action: 'ATTRIBUTE', details: 'GPT-4 fingerprint match — confidence 0.91', severity: SEVERITY.critical },
    { action: 'ATTRIBUTE', details: 'Stylometric cluster: bot-network-7', severity: SEVERITY.warning },
    { action: 'ATTRIBUTE', details: 'Attribution inconclusive — archiving item', severity: SEVERITY.info },
    { action: 'ALERT',     details: 'Coordinated inauthentic behaviour pattern detected', severity: SEVERITY.critical },
    { action: 'ATTRIBUTE', details: 'LLaMA-3 origin — 83% probability', severity: SEVERITY.warning },
  ],
}

function pickSimLogEntry() {
  const agentDef = AGENT_DEFINITIONS[Math.floor(Math.random() * AGENT_DEFINITIONS.length)]
  const templates = SIM_TEMPLATES[agentDef.id]
  const tpl = templates[Math.floor(Math.random() * templates.length)]
  return makeLogEntry({ agentId: agentDef.id, agentName: agentDef.name, ...tpl })
}

// Build a short seeded backlog so the log is never empty on mount
function buildInitialLog() {
  const entries = []
  const baseTime = Date.now()
  const offsets = [180, 150, 120, 90, 70, 50, 35, 20, 10, 4]
  offsets.forEach((secAgo) => {
    const entry = pickSimLogEntry()
    entry.timestamp = new Date(baseTime - secAgo * 1000)
    entries.push(entry)
  })
  return entries
}

// ---------------------------------------------------------------------------
// Initial state factories
// ---------------------------------------------------------------------------

function buildInitialAgents() {
  return AGENT_DEFINITIONS.map((def) => ({
    ...def,
    status: 'running',
    uptimeSeconds: 0,
    lastActivity: new Date(),
    processedCount: 0,
    isProcessing: false,
  }))
}

function buildInitialQueue() {
  return { length: 0, ratePerMin: 0 }
}

// ---------------------------------------------------------------------------
// StatusDot
// ---------------------------------------------------------------------------

function StatusDot({ isProcessing, status }) {
  const colorMap = { running: 'bg-success-500', idle: 'bg-warning-500', error: 'bg-danger-600' }
  return (
    <span className="relative inline-flex size-3">
      {isProcessing && status === 'running' && (
        <span className="absolute inline-flex size-full animate-ping rounded-full bg-success-400 opacity-75" aria-hidden="true" />
      )}
      <span className={classNames('relative inline-flex size-3 rounded-full', colorMap[status] ?? colorMap.idle)} />
    </span>
  )
}

// ---------------------------------------------------------------------------
// WsStatusPill — WebSocket connection indicator
// ---------------------------------------------------------------------------

function WsStatusPill({ status }) {
  const map = {
    connected:    { icon: Wifi,    label: 'Connected',    className: 'border-success-100 bg-success-50 text-success-700 dark:border-success-700/40 dark:bg-success-950 dark:text-success-100' },
    reconnecting: { icon: Radio,   label: 'Reconnecting…', className: 'border-warning-100 bg-warning-50 text-warning-700 dark:border-warning-700/40 dark:bg-warning-950 dark:text-warning-100' },
    disconnected: { icon: WifiOff, label: 'Disconnected',  className: 'border-slate-200 bg-slate-50 text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-400' },
    simulated:    { icon: CheckCircle2, label: 'Simulated feed', className: 'border-primary-100 bg-primary-50 text-primary-700 dark:border-primary-700/40 dark:bg-primary-950 dark:text-primary-100' },
  }
  const cfg = map[status] ?? map.disconnected
  const Icon = cfg.icon
  return (
    <span className={classNames('inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-xs font-semibold', cfg.className)}>
      <Icon size={12} aria-hidden="true" />
      {cfg.label}
    </span>
  )
}

// ---------------------------------------------------------------------------
// AgentCard
// ---------------------------------------------------------------------------

function AgentCard({ agent }) {
  const Icon = agent.icon
  const statusLabel   = { running: 'Running', idle: 'Idle', error: 'Error' }
  const statusVariant = { running: 'success', idle: 'warning', error: 'danger' }
  const iconBg = {
    primary: 'bg-primary-50 text-primary-700 dark:bg-primary-950 dark:text-primary-100',
    warning: 'bg-warning-50 text-warning-700 dark:bg-warning-950 dark:text-warning-100',
    danger:  'bg-danger-50 text-danger-700 dark:bg-danger-950 dark:text-danger-100',
  }
  const glowBorder = {
    primary: 'border-primary-200 dark:border-primary-800/60',
    warning: 'border-warning-200 dark:border-warning-800/60',
    danger:  'border-danger-200 dark:border-danger-800/60',
  }
  const isActive = agent.status === 'running' && agent.isProcessing

  return (
    <article className={classNames(
      'relative overflow-hidden rounded-lg border bg-white p-5 transition-all duration-300 dark:bg-slate-900',
      isActive ? glowBorder[agent.color] : 'border-slate-200 dark:border-slate-800',
    )}>
      {isActive && (
        <span className={classNames(
          'absolute inset-x-0 top-0 h-0.5 animate-pulse',
          agent.color === 'primary' && 'bg-primary-400',
          agent.color === 'warning' && 'bg-warning-400',
          agent.color === 'danger'  && 'bg-danger-500',
        )} aria-hidden="true" />
      )}
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className={classNames('grid size-10 shrink-0 place-items-center rounded-lg', iconBg[agent.color])}>
            <Icon size={20} aria-hidden="true" />
          </div>
          <div>
            <h3 className="font-semibold leading-tight">{agent.name}</h3>
            <div className="mt-1 flex items-center gap-1.5">
              <StatusDot status={agent.status} isProcessing={agent.isProcessing} />
              <Badge variant={statusVariant[agent.status]}>{statusLabel[agent.status]}</Badge>
            </div>
          </div>
        </div>
      </div>
      <p className="mt-3 text-sm leading-6 text-slate-600 dark:text-slate-400">{agent.description}</p>
      <div className="mt-4 grid grid-cols-3 gap-3">
        {[
          { icon: Clock,    label: 'Uptime',         value: agent.status === 'error' ? '—' : formatUptime(agent.uptimeSeconds) },
          { icon: Activity, label: 'Last activity',  value: formatRelativeTime(agent.lastActivity) },
          { icon: Layers,   label: 'Processed',      value: formatNumber(agent.processedCount) },
        ].map(({ icon: Ic, label, value }) => (
          <div key={label} className="rounded-lg border border-slate-100 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950">
            <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              <Ic size={11} aria-hidden="true" /> {label}
            </div>
            <p className="mt-1 text-sm font-bold">{value}</p>
          </div>
        ))}
      </div>
    </article>
  )
}

// ---------------------------------------------------------------------------
// ProcessingQueue
// ---------------------------------------------------------------------------

function ProcessingQueue({ queue }) {
  const utilisation = Math.min(100, Math.round((queue.length / QUEUE_CAPACITY) * 100))
  const isBacklog    = utilisation >= BACKLOG_THRESHOLD
  const barColor     = isBacklog ? 'bg-danger-500' : utilisation >= 40 ? 'bg-warning-500' : 'bg-success-500'

  return (
    <Card title="Processing Queue">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { icon: Layers,    label: 'In queue',    value: queue.length,       colorClass: 'bg-primary-50 text-primary-700 dark:bg-primary-950 dark:text-primary-100' },
          { icon: TrendingUp,label: 'Rate',        value: `~${queue.ratePerMin}/min`, colorClass: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200' },
          { icon: Cpu,       label: 'Utilisation', value: `${utilisation}%`,  colorClass: 'bg-warning-50 text-warning-700 dark:bg-warning-950 dark:text-warning-100' },
          { icon: Zap,       label: 'Capacity',    value: QUEUE_CAPACITY,     colorClass: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200' },
        ].map(({ icon: Ic, label, value, colorClass }) => (
          <div key={label} className="flex items-center gap-3 rounded-lg border border-slate-100 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950">
            <div className={classNames('grid size-9 shrink-0 place-items-center rounded-lg', colorClass)}>
              <Ic size={18} aria-hidden="true" />
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">{label}</p>
              <p className="mt-0.5 text-xl font-bold">{value}</p>
            </div>
          </div>
        ))}
      </div>

      <div className="mt-5">
        <div className="flex items-center justify-between text-xs font-semibold">
          <span className="text-slate-600 dark:text-slate-300">Queue utilisation</span>
          <span className={classNames(isBacklog ? 'text-danger-600 dark:text-danger-400' : 'text-slate-600 dark:text-slate-300')}>
            {utilisation}% of {QUEUE_CAPACITY}
          </span>
        </div>
        <div className="mt-2 h-3 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
          <div
            className={classNames('h-full rounded-full transition-all duration-700 ease-out', barColor)}
            style={{ width: `${utilisation}%` }}
            role="progressbar" aria-valuenow={utilisation} aria-valuemin={0} aria-valuemax={100}
          />
        </div>
      </div>

      {isBacklog && (
        <div className="mt-4 flex items-start gap-3 rounded-lg border border-danger-100 bg-danger-50 p-4 text-sm text-danger-700 dark:border-danger-700/40 dark:bg-danger-950 dark:text-danger-100">
          <AlertTriangle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <p>Queue backlog detected — utilisation above {BACKLOG_THRESHOLD}%. Agents may be processing slower than the ingest rate.</p>
        </div>
      )}
    </Card>
  )
}

// ---------------------------------------------------------------------------
// ActivityLog
// ---------------------------------------------------------------------------

const SEVERITY_CONFIG = {
  info:     { label: 'INFO',     badgeVariant: 'primary', rowClass: '', icon: Info },
  warning:  { label: 'WARN',     badgeVariant: 'warning', rowClass: 'bg-warning-50/40 dark:bg-warning-950/20', icon: AlertTriangle },
  critical: { label: 'CRITICAL', badgeVariant: 'danger',  rowClass: 'bg-danger-50/40 dark:bg-danger-950/20',  icon: ShieldAlert },
}

const AGENT_FILTER_OPTIONS = [
  { value: 'all',      label: 'All agents' },
  { value: 'observer', label: 'Observer' },
  { value: 'risk',     label: 'Risk' },
  { value: 'forensic', label: 'Forensic' },
]

const SEVERITY_FILTER_OPTIONS = [
  { value: 'all',      label: 'All severities' },
  { value: 'info',     label: 'Info' },
  { value: 'warning',  label: 'Warning' },
  { value: 'critical', label: 'Critical' },
]

function ActivityLog({ entries, wsStatus }) {
  const [agentFilter,    setAgentFilter]    = useState('all')
  const [severityFilter, setSeverityFilter] = useState('all')
  const [autoScroll,     setAutoScroll]     = useState(true)
  const bottomRef = useRef(null)

  const filtered = entries.filter((e) => {
    if (agentFilter    !== 'all' && e.agentId   !== agentFilter)    return false
    if (severityFilter !== 'all' && e.severity  !== severityFilter) return false
    return true
  })

  // Auto-scroll to bottom on new entries
  useEffect(() => {
    if (autoScroll && bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [filtered.length, autoScroll])

  return (
    <Card>
      {/* toolbar */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-2">
          <Radio size={16} className="text-slate-500" aria-hidden="true" />
          <h2 className="font-bold">Activity Log</h2>
          <WsStatusPill status={wsStatus} />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {/* agent filter */}
          <div className="relative">
            <select
              className="min-h-9 appearance-none rounded-lg border border-slate-300 bg-white pl-3 pr-7 text-xs font-medium dark:border-slate-700 dark:bg-slate-950"
              value={agentFilter}
              onChange={(e) => setAgentFilter(e.target.value)}
              aria-label="Filter by agent"
            >
              {AGENT_FILTER_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
            <ChevronDown size={12} className="pointer-events-none absolute right-2 top-1/2 -translate-y-1/2 text-slate-500" aria-hidden="true" />
          </div>

          {/* severity filter */}
          <div className="relative">
            <select
              className="min-h-9 appearance-none rounded-lg border border-slate-300 bg-white pl-3 pr-7 text-xs font-medium dark:border-slate-700 dark:bg-slate-950"
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              aria-label="Filter by severity"
            >
              {SEVERITY_FILTER_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
            </select>
            <ChevronDown size={12} className="pointer-events-none absolute right-2 top-1/2 -translate-y-1/2 text-slate-500" aria-hidden="true" />
          </div>

          {/* auto-scroll toggle */}
          <button
            type="button"
            onClick={() => setAutoScroll((v) => !v)}
            className={classNames(
              'inline-flex min-h-9 items-center gap-1.5 rounded-lg border px-3 text-xs font-semibold transition',
              autoScroll
                ? 'border-primary-200 bg-primary-50 text-primary-700 dark:border-primary-700/40 dark:bg-primary-950 dark:text-primary-100'
                : 'border-slate-300 bg-white text-slate-600 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-300',
            )}
            aria-pressed={autoScroll}
          >
            {autoScroll ? <PauseCircle size={13} aria-hidden="true" /> : <PlayCircle size={13} aria-hidden="true" />}
            {autoScroll ? 'Pause scroll' : 'Resume scroll'}
          </button>
        </div>
      </div>

      {/* log table */}
      <div className="mt-4 h-80 overflow-y-auto rounded-lg border border-slate-200 dark:border-slate-800">
        {filtered.length === 0 ? (
          <div className="flex h-full items-center justify-center text-sm text-slate-500 dark:text-slate-400">
            No entries match the current filters.
          </div>
        ) : (
          <table className="w-full text-xs">
            <thead className="sticky top-0 z-10 border-b border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
              <tr>
                <th className="px-3 py-2 text-left font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">Time</th>
                <th className="px-3 py-2 text-left font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">Agent</th>
                <th className="px-3 py-2 text-left font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">Severity</th>
                <th className="px-3 py-2 text-left font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">Action</th>
                <th className="px-3 py-2 text-left font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {filtered.map((entry) => {
                const cfg = SEVERITY_CONFIG[entry.severity] ?? SEVERITY_CONFIG.info
                const SevIcon = cfg.icon
                return (
                  <tr
                    key={entry.id}
                    className={classNames('transition-colors', cfg.rowClass)}
                  >
                    <td className="whitespace-nowrap px-3 py-2 font-mono text-slate-500 dark:text-slate-400">
                      {formatTimestamp(entry.timestamp)}
                    </td>
                    <td className="whitespace-nowrap px-3 py-2 font-semibold text-slate-700 dark:text-slate-300">
                      {entry.agentName}
                    </td>
                    <td className="px-3 py-2">
                      <Badge variant={cfg.badgeVariant}>
                        <SevIcon size={9} className="mr-1" aria-hidden="true" />
                        {cfg.label}
                      </Badge>
                    </td>
                    <td className="whitespace-nowrap px-3 py-2 font-mono font-semibold text-slate-700 dark:text-slate-300">
                      {entry.action}
                    </td>
                    <td className="px-3 py-2 text-slate-600 dark:text-slate-400">
                      {entry.details}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        )}
        <div ref={bottomRef} />
      </div>

      <p className="mt-2 text-right text-xs text-slate-400 dark:text-slate-600">
        {filtered.length} / {entries.length} entries shown
      </p>
    </Card>
  )
}

// ---------------------------------------------------------------------------
// Connecting state
// ---------------------------------------------------------------------------

function ConnectingState() {
  return (
    <Card variant="bordered" className="text-center">
      <div className="mx-auto grid size-12 place-items-center rounded-lg bg-primary-50 text-primary-700 dark:bg-primary-950 dark:text-primary-100">
        <Bot size={24} aria-hidden="true" />
      </div>
      <h3 className="mt-4 text-lg font-bold">Connecting to agent runtime</h3>
      <p className="mx-auto mt-2 max-w-xl text-sm leading-6 text-slate-600 dark:text-slate-300">
        Waiting for the agent status stream. Make sure the backend is running.
      </p>
    </Card>
  )
}

// ---------------------------------------------------------------------------
// MonitorPage
// ---------------------------------------------------------------------------

/**
 * /monitor — Agent Orchestration Dashboard (Phase 3, Aug 10 – Sep 6)
 *
 * WebSocket strategy:
 *   Attempts to open ws(s)://<host>:8000/ws/alerts on mount.
 *   If the backend is unreachable it falls back to a simulation ticker.
 *   When connected, incoming messages (JSON) are expected in the shape:
 *     { type: 'log',   agentId, agentName, action, details, severity }
 *     { type: 'agent', agentId, status, processedCount }
 *   Reconnect uses exponential backoff (1s → 2s → 4s … capped at 30s).
 *   TODO: expand message handling as the backend /ws/alerts contract evolves.
 */
function MonitorPage() {
  const [agents,      setAgents]      = useState(() => buildInitialAgents())
  const [queue,       setQueue]       = useState(() => buildInitialQueue())
  const [isConnected, setIsConnected] = useState(false)
  const [logEntries,  setLogEntries]  = useState([])
  const [wsStatus,    setWsStatus]    = useState('disconnected') // 'connected'|'reconnecting'|'disconnected'|'simulated'

  const startTimesRef  = useRef({})
  const wsRef          = useRef(null)
  const backoffRef     = useRef(1000)
  const reconnectTimer = useRef(null)
  const cancelledRef   = useRef(false)

  /** Append up to LOG_MAX_ENTRIES entries, newest last. */
  const appendLog = useCallback((entry) => {
    setLogEntries((prev) => {
      const next = [...prev, entry]
      return next.length > LOG_MAX_ENTRIES ? next.slice(next.length - LOG_MAX_ENTRIES) : next
    })
  }, [])

  /** Handle a parsed WebSocket message from the real backend. */
  const handleWsMessage = useCallback((raw) => {
    let msg
    try { msg = JSON.parse(raw) } catch { return }

    if (msg.type === 'log') {
      appendLog(makeLogEntry({
        agentId:   msg.agentId   ?? 'unknown',
        agentName: msg.agentName ?? 'Unknown Agent',
        action:    msg.action    ?? 'EVENT',
        details:   msg.details   ?? '',
        severity:  msg.severity  ?? SEVERITY.info,
      }))
    }

    if (msg.type === 'agent') {
      setAgents((prev) => prev.map((a) =>
        a.id === msg.agentId
          ? { ...a, status: msg.status ?? a.status, processedCount: msg.processedCount ?? a.processedCount, lastActivity: new Date() }
          : a,
      ))
    }
  }, [appendLog])

  /** Connect (or reconnect) to the real WebSocket endpoint. */
  const connectWs = useCallback(() => {
    if (cancelledRef.current) return
    if (wsRef.current) wsRef.current.close()

    setWsStatus('reconnecting')

    let ws
    try {
      ws = new WebSocket(WS_URL)
    } catch {
      scheduleReconnect()
      return
    }

    wsRef.current = ws

    ws.onopen = () => {
      if (cancelledRef.current) { ws.close(); return }
      backoffRef.current = 1000
      setWsStatus('connected')
      appendLog(makeLogEntry({ agentId: 'system', agentName: 'System', action: 'WS_OPEN', details: `Connected to ${WS_URL}`, severity: SEVERITY.info }))
    }

    ws.onmessage = (event) => handleWsMessage(event.data)

    ws.onerror = () => {
      // onerror always fires before onclose; we handle reconnect in onclose
    }

    ws.onclose = () => {
      if (cancelledRef.current) return
      setWsStatus('reconnecting')
      appendLog(makeLogEntry({ agentId: 'system', agentName: 'System', action: 'WS_CLOSE', details: 'Connection lost — reconnecting…', severity: SEVERITY.warning }))
      scheduleReconnect()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [appendLog, handleWsMessage])

  function scheduleReconnect() {
    if (cancelledRef.current) return
    const delay = backoffRef.current
    backoffRef.current = Math.min(backoffRef.current * 2, WS_MAX_BACKOFF_MS)
    reconnectTimer.current = window.setTimeout(connectWs, delay)
  }

  // ------------------------------------------------------------------
  // Simulation fallback — only active when WS connection fails
  // ------------------------------------------------------------------
  function startSimulation() {
    if (cancelledRef.current) return

    const now = Date.now()
    startTimesRef.current = {
      observer: now - 9240 * 1000,
      risk:     now - 5400 * 1000,
      forensic: now - 3180 * 1000,
    }

    setAgents((prev) => prev.map((agent) => ({
      ...agent,
      status: 'running',
      processedCount: agent.id === 'observer' ? 1842 : agent.id === 'risk' ? 1204 : 387,
      lastActivity: new Date(now - (agent.id === 'forensic' ? 120000 : 15000)),
      isProcessing: agent.id !== 'forensic',
    })))

    setQueue({ length: 12, ratePerMin: 45 })
    setLogEntries(buildInitialLog())
    setIsConnected(true)
    setWsStatus('simulated')

    // Uptime + queue ticker (1 s)
    const uptimeTick = window.setInterval(() => {
      if (cancelledRef.current) { window.clearInterval(uptimeTick); return }
      const tickNow = Date.now()
      setAgents((prev) => prev.map((agent) => {
        const startMs = startTimesRef.current[agent.id] ?? tickNow
        const uptimeSeconds = Math.floor((tickNow - startMs) / 1000)
        const bump = agent.isProcessing && Math.random() < 0.33 ? 1 : 0
        return { ...agent, uptimeSeconds, processedCount: agent.processedCount + bump, lastActivity: bump > 0 ? new Date(tickNow) : agent.lastActivity }
      }))
      setQueue((prev) => {
        const delta = Math.random() < 0.5 ? 1 : -1
        return { ...prev, length: Math.max(0, Math.min(30, prev.length + delta)) }
      })
    }, 1000)

    // Log entry emitter
    const logTick = window.setInterval(() => {
      if (cancelledRef.current) { window.clearInterval(logTick); return }
      appendLog(pickSimLogEntry())
    }, SIM_LOG_INTERVAL_MS)

    return () => {
      window.clearInterval(uptimeTick)
      window.clearInterval(logTick)
    }
  }

  // ------------------------------------------------------------------
  // Mount: try real WS, fall back to simulation after first failure
  // ------------------------------------------------------------------
  useEffect(() => {
    cancelledRef.current = false
    let simCleanup

    // Try to open the WebSocket; on first close/error (before open), fall back
    let hasOpened = false
    const ws = new WebSocket(WS_URL)
    wsRef.current = ws

    ws.onopen = () => {
      hasOpened = true
      backoffRef.current = 1000
      setWsStatus('connected')
      setIsConnected(true)
      setLogEntries(buildInitialLog())
      appendLog(makeLogEntry({ agentId: 'system', agentName: 'System', action: 'WS_OPEN', details: `Connected to ${WS_URL}`, severity: SEVERITY.info }))

      // seed agents with running state
      const now = Date.now()
      startTimesRef.current = { observer: now - 9240 * 1000, risk: now - 5400 * 1000, forensic: now - 3180 * 1000 }
      setAgents((prev) => prev.map((agent) => ({
        ...agent, status: 'running', isProcessing: true,
        processedCount: agent.id === 'observer' ? 1842 : agent.id === 'risk' ? 1204 : 387,
        lastActivity: new Date(now - 15000),
      })))
      setQueue({ length: 12, ratePerMin: 45 })

      // uptime ticker when WS is live
      const uptimeTick = window.setInterval(() => {
        if (cancelledRef.current) { window.clearInterval(uptimeTick); return }
        const tickNow = Date.now()
        setAgents((prev) => prev.map((agent) => {
          const startMs = startTimesRef.current[agent.id] ?? tickNow
          return { ...agent, uptimeSeconds: Math.floor((tickNow - startMs) / 1000) }
        }))
      }, 1000)
    }

    ws.onmessage = (event) => handleWsMessage(event.data)

    ws.onerror = () => {}

    ws.onclose = () => {
      if (cancelledRef.current) return
      if (!hasOpened) {
        // Never connected — use simulation
        simCleanup = startSimulation()
      } else {
        setWsStatus('reconnecting')
        appendLog(makeLogEntry({ agentId: 'system', agentName: 'System', action: 'WS_CLOSE', details: 'Connection lost — reconnecting…', severity: SEVERITY.warning }))
        scheduleReconnect()
      }
    }

    return () => {
      cancelledRef.current = true
      if (reconnectTimer.current) window.clearTimeout(reconnectTimer.current)
      if (wsRef.current) wsRef.current.close()
      if (typeof simCleanup === 'function') simCleanup()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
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
              Live status of the Observer, Risk, and Forensic agents — uptime, processed items,
              processing queue, and real-time activity log.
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

          {/* activity log */}
          <ActivityLog entries={logEntries} wsStatus={wsStatus} />
        </>
      )}
    </div>
  )
}

export default MonitorPage
