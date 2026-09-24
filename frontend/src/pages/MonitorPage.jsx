import { useCallback, useEffect, useRef, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  Bot,
  CheckCircle2,
  ChevronDown,
  Clock,
  Cpu,
  Database,
  Eye,
  Fingerprint,
  Gauge,
  Info,
  Layers,
  MemoryStick,
  PauseCircle,
  PlayCircle,
  Power,
  Radio,
  RefreshCw,
  ShieldAlert,
  Square,
  TrendingUp,
  Wifi,
  WifiOff,
  Zap,
} from 'lucide-react'
import { Badge, Button, Card, Modal } from '../components/index.js'
import { useAlertStore } from '../hooks/useAlertStore.jsx'
import { controlAgent, getAgentStatus, getHealth } from '../services/api.js'
import { classNames } from '../utils/classNames.js'

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------

const QUEUE_CAPACITY    = 100
const BACKLOG_THRESHOLD = 70
const LOG_MAX_ENTRIES   = 200
const WS_URL            = `${window.location.protocol === 'https:' ? 'wss' : 'ws'}://${window.location.hostname}:8000/ws/alerts`
const WS_MAX_BACKOFF_MS = 30_000
const SIM_LOG_INTERVAL_MS = 3_500

// ---------------------------------------------------------------------------
// Agent definitions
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

const SEVERITY = { info: 'info', warning: 'warning', critical: 'critical' }

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function formatUptime(s) {
  if (s < 60) return `${s}s`
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60)
  return h > 0 ? `${h}h ${m}m` : `${m}m`
}

function formatRelativeTime(date) {
  if (!date) return '—'
  const d = Math.floor((Date.now() - date.getTime()) / 1000)
  if (d < 5)  return 'just now'
  if (d < 60) return `${d}s ago`
  const m = Math.floor(d / 60)
  if (m < 60) return `${m} min ago`
  return `${Math.floor(m / 60)}h ago`
}

function formatTimestamp(date) {
  return date.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

function formatNumber(n) {
  return n.toLocaleString('en-IN')
}

function makeLogEntry({ agentId, agentName, action, details, severity = SEVERITY.info }) {
  return {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    timestamp: new Date(),
    agentId, agentName, action, details, severity,
  }
}

// ---------------------------------------------------------------------------
// Simulation data
// ---------------------------------------------------------------------------

const SIM_TEMPLATES = {
  observer: [
    { action: 'INGEST',    details: 'Received 3 items from JSON feed connector',        severity: SEVERITY.info },
    { action: 'INGEST',    details: 'Telegram batch normalised (7 items)',              severity: SEVERITY.info },
    { action: 'INGEST',    details: 'Twitter scrape returned 12 new posts',             severity: SEVERITY.info },
    { action: 'WARN',      details: 'Connector timeout — retrying JSON feed',           severity: SEVERITY.warning },
    { action: 'INGEST',    details: 'Email connector delivered 2 flagged messages',     severity: SEVERITY.info },
  ],
  risk: [
    { action: 'SCORE',     details: 'Text scored 0.82 — routed to Forensic Agent',      severity: SEVERITY.warning },
    { action: 'SCORE',     details: 'Batch of 5 items scored SAFE (avg 0.14)',          severity: SEVERITY.info },
    { action: 'SCORE',     details: 'High-entropy text detected, risk 0.91',            severity: SEVERITY.critical },
    { action: 'LABEL',     details: 'Intent classified as PHISHING (conf 0.87)',        severity: SEVERITY.warning },
    { action: 'SCORE',     details: '14 items processed — queue cleared',               severity: SEVERITY.info },
  ],
  forensic: [
    { action: 'ATTRIBUTE', details: 'GPT-4 fingerprint match — confidence 0.91',       severity: SEVERITY.critical },
    { action: 'ATTRIBUTE', details: 'Stylometric cluster: bot-network-7',              severity: SEVERITY.warning },
    { action: 'ATTRIBUTE', details: 'Attribution inconclusive — archiving item',       severity: SEVERITY.info },
    { action: 'ALERT',     details: 'Coordinated inauthentic behaviour pattern found', severity: SEVERITY.critical },
    { action: 'ATTRIBUTE', details: 'LLaMA-3 origin — 83% probability',               severity: SEVERITY.warning },
  ],
}

function pickSimLogEntry() {
  const def = AGENT_DEFINITIONS[Math.floor(Math.random() * AGENT_DEFINITIONS.length)]
  const tpls = SIM_TEMPLATES[def.id]
  return makeLogEntry({ agentId: def.id, agentName: def.name, ...tpls[Math.floor(Math.random() * tpls.length)] })
}

function buildInitialLog() {
  const base = Date.now()
  return [180, 150, 120, 90, 70, 50, 35, 20, 10, 4].map((secAgo) => {
    const e = pickSimLogEntry()
    e.timestamp = new Date(base - secAgo * 1000)
    return e
  })
}

function buildInitialAgents() {
  return AGENT_DEFINITIONS.map((def) => ({
    ...def, status: 'running', uptimeSeconds: 0,
    lastActivity: new Date(), processedCount: 0, isProcessing: false,
  }))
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
// WsStatusPill
// ---------------------------------------------------------------------------

function WsStatusPill({ status }) {
  const map = {
    connected:    { icon: Wifi,         label: 'Connected',      cls: 'border-success-100 bg-success-50 text-success-700 dark:border-success-700/40 dark:bg-success-950 dark:text-success-100' },
    reconnecting: { icon: Radio,        label: 'Reconnecting…',  cls: 'border-warning-100 bg-warning-50 text-warning-700 dark:border-warning-700/40 dark:bg-warning-950 dark:text-warning-100' },
    disconnected: { icon: WifiOff,      label: 'Disconnected',   cls: 'border-slate-200 bg-slate-50 text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-400' },
    simulated:    { icon: CheckCircle2, label: 'Simulated feed', cls: 'border-primary-100 bg-primary-50 text-primary-700 dark:border-primary-700/40 dark:bg-primary-950 dark:text-primary-100' },
  }
  const cfg = map[status] ?? map.disconnected
  const Icon = cfg.icon
  return (
    <span className={classNames('inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-xs font-semibold', cfg.cls)}>
      <Icon size={12} aria-hidden="true" /> {cfg.label}
    </span>
  )
}

// ---------------------------------------------------------------------------
// AgentCard — includes Start / Stop / Restart controls
// ---------------------------------------------------------------------------

function AgentCard({ agent, onControl }) {
  const Icon = agent.icon
  const statusLabel   = { running: 'Running', idle: 'Idle', error: 'Error' }
  const statusVariant = { running: 'success',  idle: 'warning', error: 'danger' }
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

      {/* header */}
      <div className="flex items-start gap-3">
        <div className={classNames('grid size-10 shrink-0 place-items-center rounded-lg', iconBg[agent.color])}>
          <Icon size={20} aria-hidden="true" />
        </div>
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold leading-tight">{agent.name}</h3>
          <div className="mt-1 flex items-center gap-1.5">
            <StatusDot status={agent.status} isProcessing={agent.isProcessing} />
            <Badge variant={statusVariant[agent.status]}>{statusLabel[agent.status]}</Badge>
          </div>
        </div>
      </div>

      <p className="mt-3 text-sm leading-6 text-slate-600 dark:text-slate-400">{agent.description}</p>

      {/* stats */}
      <div className="mt-4 grid grid-cols-3 gap-2">
        {[
          { icon: Clock,    label: 'Uptime',        value: agent.status === 'error' ? '—' : formatUptime(agent.uptimeSeconds) },
          { icon: Activity, label: 'Last activity', value: formatRelativeTime(agent.lastActivity) },
          { icon: Layers,   label: 'Processed',     value: formatNumber(agent.processedCount) },
        ].map(({ icon: Ic, label, value }) => (
          <div key={label} className="rounded-lg border border-slate-100 bg-slate-50 p-2.5 dark:border-slate-800 dark:bg-slate-950">
            <div className="flex items-center gap-1 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              <Ic size={10} aria-hidden="true" /> {label}
            </div>
            <p className="mt-1 text-sm font-bold">{value}</p>
          </div>
        ))}
      </div>

      {/* controls */}
      <div className="mt-4 flex gap-2 border-t border-slate-100 pt-4 dark:border-slate-800">
        <Button
          className="flex-1 text-xs"
          disabled={agent.status === 'running'}
          onClick={() => onControl(agent, 'start')}
          variant="secondary"
        >
          <PlayCircle size={14} aria-hidden="true" /> Start
        </Button>
        <Button
          className="flex-1 text-xs"
          disabled={agent.status !== 'running'}
          onClick={() => onControl(agent, 'stop')}
          variant="secondary"
        >
          <Square size={14} aria-hidden="true" /> Stop
        </Button>
        <Button
          className="flex-1 text-xs"
          onClick={() => onControl(agent, 'restart')}
          variant="secondary"
        >
          <RefreshCw size={14} aria-hidden="true" /> Restart
        </Button>
      </div>
    </article>
  )
}

// ---------------------------------------------------------------------------
// Agent control confirmation modal
// ---------------------------------------------------------------------------

function ControlModal({ onClose, onConfirm, open, pending }) {
  if (!pending) return null

  const actionLabel = { start: 'start', stop: 'stop', restart: 'restart' }
  const actionVariant = { start: 'primary', stop: 'danger', restart: 'secondary' }
  const isDestructive = pending.action === 'stop'

  return (
    <Modal
      isOpen={open}
      onClose={onClose}
      title={`${pending.action.charAt(0).toUpperCase() + pending.action.slice(1)} agent`}
      actions={
        <>
          <Button onClick={onClose} variant="secondary">Cancel</Button>
          <Button onClick={onConfirm} variant={actionVariant[pending.action]}>
            Confirm {actionLabel[pending.action]}
          </Button>
        </>
      }
    >
      {isDestructive ? (
        <div className="flex items-start gap-3">
          <AlertTriangle className="mt-0.5 size-5 shrink-0 text-danger-600" aria-hidden="true" />
          <p>
            Are you sure you want to <strong>stop</strong> the{' '}
            <strong>{pending.agent.name}</strong>? It will stop processing new items
            immediately. Items currently in the queue will be held until the agent restarts.
          </p>
        </div>
      ) : (
        <p>
          {pending.action === 'restart' ? 'Restart' : 'Start'} the{' '}
          <strong>{pending.agent.name}</strong>?
          {pending.action === 'restart' && ' In-flight items will be re-queued.'}
        </p>
      )}
    </Modal>
  )
}

// ---------------------------------------------------------------------------
// ProcessingQueue
// ---------------------------------------------------------------------------

function ProcessingQueue({ queue }) {
  const util     = Math.min(100, Math.round((queue.length / QUEUE_CAPACITY) * 100))
  const isBacklog = util >= BACKLOG_THRESHOLD
  const barColor  = isBacklog ? 'bg-danger-500' : util >= 40 ? 'bg-warning-500' : 'bg-success-500'

  return (
    <Card title="Processing Queue">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { icon: Layers,     label: 'In queue',    value: queue.length,          cls: 'bg-primary-50 text-primary-700 dark:bg-primary-950 dark:text-primary-100' },
          { icon: TrendingUp, label: 'Rate',        value: `~${queue.ratePerMin}/min`, cls: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200' },
          { icon: Cpu,        label: 'Utilisation', value: `${util}%`,            cls: 'bg-warning-50 text-warning-700 dark:bg-warning-950 dark:text-warning-100' },
          { icon: Zap,        label: 'Capacity',    value: QUEUE_CAPACITY,        cls: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200' },
        ].map(({ icon: Ic, label, value, cls }) => (
          <div key={label} className="flex items-center gap-3 rounded-lg border border-slate-100 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950">
            <div className={classNames('grid size-9 shrink-0 place-items-center rounded-lg', cls)}>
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
            {util}% of {QUEUE_CAPACITY}
          </span>
        </div>
        <div className="mt-2 h-3 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
          <div
            className={classNames('h-full rounded-full transition-all duration-700 ease-out', barColor)}
            style={{ width: `${util}%` }}
            role="progressbar" aria-valuenow={util} aria-valuemin={0} aria-valuemax={100}
          />
        </div>
      </div>

      {isBacklog && (
        <div className="mt-4 flex items-start gap-3 rounded-lg border border-danger-100 bg-danger-50 p-4 text-sm text-danger-700 dark:border-danger-700/40 dark:bg-danger-950 dark:text-danger-100">
          <AlertTriangle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <p>Queue backlog — utilisation above {BACKLOG_THRESHOLD}%. Agents processing slower than ingest rate.</p>
        </div>
      )}
    </Card>
  )
}

// ---------------------------------------------------------------------------
// SystemHealth
// ---------------------------------------------------------------------------

function DbStatusDot({ connected }) {
  return (
    <span className={classNames(
      'inline-flex size-2.5 rounded-full',
      connected ? 'bg-success-500' : 'bg-danger-600',
    )} aria-hidden="true" />
  )
}

function SystemHealth({ health }) {
  const avgResponseMs = health.responseTimes.length > 0
    ? Math.round(health.responseTimes.reduce((a, b) => a + b, 0) / health.responseTimes.length)
    : null

  const responseColor = avgResponseMs === null ? 'text-slate-500'
    : avgResponseMs < 200 ? 'text-success-700 dark:text-success-300'
    : avgResponseMs < 800 ? 'text-warning-700 dark:text-warning-300'
    : 'text-danger-600 dark:text-danger-400'

  return (
    <Card title="System Health">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {/* API response time */}
        <div className="rounded-lg border border-slate-100 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            <Gauge size={13} aria-hidden="true" /> API response
          </div>
          <p className={classNames('mt-2 text-xl font-bold', responseColor)}>
            {avgResponseMs !== null ? `${avgResponseMs} ms` : '—'}
          </p>
          <p className="mt-1 text-xs text-slate-400 dark:text-slate-600">
            avg of last {Math.min(health.responseTimes.length, 100)} requests
          </p>
        </div>

        {/* CPU */}
        <div className="rounded-lg border border-slate-100 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            <Cpu size={13} aria-hidden="true" /> CPU usage
          </div>
          <p className="mt-2 text-xl font-bold">
            {health.cpu !== null ? `${health.cpu}%` : '—'}
          </p>
          {health.cpu === null && (
            <p className="mt-1 text-xs text-slate-400 dark:text-slate-600">not exposed by backend</p>
          )}
        </div>

        {/* Memory */}
        <div className="rounded-lg border border-slate-100 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            <MemoryStick size={13} aria-hidden="true" /> Memory
          </div>
          <p className="mt-2 text-xl font-bold">
            {health.memory !== null ? `${health.memory}%` : '—'}
          </p>
          {health.memory === null && (
            <p className="mt-1 text-xs text-slate-400 dark:text-slate-600">not exposed by backend</p>
          )}
        </div>

        {/* DB connections */}
        <div className="rounded-lg border border-slate-100 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
            <Database size={13} aria-hidden="true" /> Databases
          </div>
          <div className="mt-2 space-y-2">
            <div className="flex items-center gap-2 text-sm">
              <DbStatusDot connected={health.mongodb} />
              <span className="font-medium">MongoDB</span>
              <span className={classNames('ml-auto text-xs font-semibold', health.mongodb ? 'text-success-700 dark:text-success-300' : 'text-danger-600 dark:text-danger-400')}>
                {health.mongodb ? 'Connected' : 'Disconnected'}
              </span>
            </div>
            <div className="flex items-center gap-2 text-sm">
              <DbStatusDot connected={health.chromadb} />
              <span className="font-medium">ChromaDB</span>
              <span className={classNames('ml-auto text-xs font-semibold', health.chromadb ? 'text-success-700 dark:text-success-300' : 'text-danger-600 dark:text-danger-400')}>
                {health.chromadb ? 'Connected' : 'Disconnected'}
              </span>
            </div>
          </div>
        </div>
      </div>
    </Card>
  )
}

// ---------------------------------------------------------------------------
// ActivityLog
// ---------------------------------------------------------------------------

const SEVERITY_CONFIG = {
  info:     { label: 'INFO',     badgeVariant: 'primary', rowClass: '',                                              icon: Info },
  warning:  { label: 'WARN',     badgeVariant: 'warning', rowClass: 'bg-warning-50/40 dark:bg-warning-950/20',      icon: AlertTriangle },
  critical: { label: 'CRITICAL', badgeVariant: 'danger',  rowClass: 'bg-danger-50/40 dark:bg-danger-950/20',        icon: ShieldAlert },
}

const AGENT_FILTER_OPTS   = [
  { value: 'all',      label: 'All agents' },
  { value: 'observer', label: 'Observer' },
  { value: 'risk',     label: 'Risk' },
  { value: 'forensic', label: 'Forensic' },
]

const SEVERITY_FILTER_OPTS = [
  { value: 'all',      label: 'All severities' },
  { value: 'info',     label: 'Info' },
  { value: 'warning',  label: 'Warning' },
  { value: 'critical', label: 'Critical' },
]

function ActivityLog({ entries, wsStatus }) {
  const [agentF,    setAgentF]    = useState('all')
  const [severityF, setSeverityF] = useState('all')
  const [autoScroll, setAutoScroll] = useState(true)
  const bottomRef = useRef(null)

  const filtered = entries.filter((e) => {
    if (agentF    !== 'all' && e.agentId  !== agentF)    return false
    if (severityF !== 'all' && e.severity !== severityF) return false
    return true
  })

  useEffect(() => {
    if (autoScroll && bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [filtered.length, autoScroll])

  return (
    <Card>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-2">
          <Radio size={16} className="text-slate-500" aria-hidden="true" />
          <h2 className="font-bold">Activity Log</h2>
          <WsStatusPill status={wsStatus} />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {[
            { label: 'Filter by agent',    value: agentF,    set: setAgentF,    opts: AGENT_FILTER_OPTS },
            { label: 'Filter by severity', value: severityF, set: setSeverityF, opts: SEVERITY_FILTER_OPTS },
          ].map(({ label, value, set, opts }) => (
            <div key={label} className="relative">
              <select
                className="min-h-9 appearance-none rounded-lg border border-slate-300 bg-white pl-3 pr-7 text-xs font-medium dark:border-slate-700 dark:bg-slate-950"
                value={value} onChange={(e) => set(e.target.value)} aria-label={label}
              >
                {opts.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
              </select>
              <ChevronDown size={12} className="pointer-events-none absolute right-2 top-1/2 -translate-y-1/2 text-slate-500" aria-hidden="true" />
            </div>
          ))}

          <button
            type="button"
            onClick={() => setAutoScroll((v) => !v)}
            aria-pressed={autoScroll}
            className={classNames(
              'inline-flex min-h-9 items-center gap-1.5 rounded-lg border px-3 text-xs font-semibold transition',
              autoScroll
                ? 'border-primary-200 bg-primary-50 text-primary-700 dark:border-primary-700/40 dark:bg-primary-950 dark:text-primary-100'
                : 'border-slate-300 bg-white text-slate-600 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-300',
            )}
          >
            {autoScroll ? <PauseCircle size={13} aria-hidden="true" /> : <PlayCircle size={13} aria-hidden="true" />}
            {autoScroll ? 'Pause scroll' : 'Resume scroll'}
          </button>
        </div>
      </div>

      <div className="mt-4 h-80 overflow-y-auto rounded-lg border border-slate-200 dark:border-slate-800">
        {filtered.length === 0 ? (
          <div className="flex h-full items-center justify-center text-sm text-slate-500 dark:text-slate-400">
            No entries match the current filters.
          </div>
        ) : (
          <table className="w-full text-xs">
            <thead className="sticky top-0 z-10 border-b border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
              <tr>
                {['Time', 'Agent', 'Severity', 'Action', 'Details'].map((h) => (
                  <th key={h} className="px-3 py-2 text-left font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {filtered.map((entry) => {
                const cfg = SEVERITY_CONFIG[entry.severity] ?? SEVERITY_CONFIG.info
                const SevIcon = cfg.icon
                return (
                  <tr key={entry.id} className={classNames('transition-colors', cfg.rowClass)}>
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
                    <td className="px-3 py-2 text-slate-600 dark:text-slate-400">{entry.details}</td>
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
// ConnectingState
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
 *   Attempts ws(s)://<host>:8000/ws/alerts on mount.
 *   Falls back to simulation ticker if backend is unreachable.
 *   Messages: { type: 'log',   agentId, agentName, action, details, severity }
 *             { type: 'agent', agentId, status, processedCount }
 *   Reconnect: exponential backoff capped at 30 s.
 *
 * Agent controls:
 *   Stop requires confirmation modal.
 *   Calls POST /api/v1/agents/{start|stop|restart}.
 *   TODO: backend does not yet expose these endpoints; simulated locally.
 *
 * System health:
 *   TODO: poll GET /api/v1/health (or equivalent) for CPU/memory/DB status.
 *   Currently driven by simulation until endpoint exists.
 */
function MonitorPage() {
  const { pushCritical } = useAlertStore()

  const [agents,      setAgents]      = useState(() => buildInitialAgents())
  const [queue,       setQueue]       = useState({ length: 0, ratePerMin: 0 })
  const [health,      setHealth]      = useState({
    responseTimes: [], cpu: null, memory: null, mongodb: false, chromadb: false,
  })
  const [isConnected, setIsConnected] = useState(false)
  const [logEntries,  setLogEntries]  = useState([])
  const [wsStatus,    setWsStatus]    = useState('disconnected')

  // Agent control modal
  const [controlPending, setControlPending] = useState(null) // { agent, action }
  const [controlLoading, setControlLoading] = useState(false)

  const startTimesRef  = useRef({})
  const wsRef          = useRef(null)
  const backoffRef     = useRef(1000)
  const reconnectTimer = useRef(null)
  const cancelledRef   = useRef(false)

  // ------------------------------------------------------------------
  // Log helpers
  // ------------------------------------------------------------------

  const appendLog = useCallback((entry) => {
    setLogEntries((prev) => {
      const next = [...prev, entry]
      return next.length > LOG_MAX_ENTRIES ? next.slice(next.length - LOG_MAX_ENTRIES) : next
    })
    if (entry.severity === SEVERITY.critical) {
      pushCritical(entry.details)
    }
  }, [pushCritical])

  // ------------------------------------------------------------------
  // WebSocket message handler
  // ------------------------------------------------------------------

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

    if (msg.type === 'health') {
      setHealth((prev) => ({
        ...prev,
        cpu: msg.cpu ?? prev.cpu,
        memory: msg.memory ?? prev.memory,
        mongodb: msg.mongodb ?? prev.mongodb,
        chromadb: msg.chromadb ?? prev.chromadb,
        responseTimes: msg.responseTime
          ? [...prev.responseTimes, msg.responseTime].slice(-100)
          : prev.responseTimes,
      }))
    }
  }, [appendLog])

  // ------------------------------------------------------------------
  // Reconnect helpers
  // ------------------------------------------------------------------

  const connectWs = useCallback(() => {
    if (cancelledRef.current) return
    if (wsRef.current) wsRef.current.close()
    setWsStatus('reconnecting')
    let ws
    try { ws = new WebSocket(WS_URL) } catch { scheduleReconnect(); return }
    wsRef.current = ws
    ws.onopen = () => {
      if (cancelledRef.current) { ws.close(); return }
      backoffRef.current = 1000
      setWsStatus('connected')
      appendLog(makeLogEntry({ agentId: 'system', agentName: 'System', action: 'WS_OPEN', details: `Connected to ${WS_URL}`, severity: SEVERITY.info }))
    }
    ws.onmessage = (e) => handleWsMessage(e.data)
    ws.onerror = () => {}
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
  // Simulation fallback
  // ------------------------------------------------------------------

  function startSimulation() {
    if (cancelledRef.current) return
    const now = Date.now()
    startTimesRef.current = {
      observer: now - 9240 * 1000,
      risk:     now - 5400 * 1000,
      forensic: now - 3180 * 1000,
    }
    setAgents((prev) => prev.map((a) => ({
      ...a, status: 'running',
      processedCount: a.id === 'observer' ? 1842 : a.id === 'risk' ? 1204 : 387,
      lastActivity: new Date(now - (a.id === 'forensic' ? 120000 : 15000)),
      isProcessing: a.id !== 'forensic',
    })))
    setQueue({ length: 12, ratePerMin: 45 })
    setHealth({
      responseTimes: Array.from({ length: 30 }, () => Math.round(80 + Math.random() * 120)),
      cpu: 34, memory: 58, mongodb: true, chromadb: true,
    })
    setLogEntries(buildInitialLog())
    setIsConnected(true)
    setWsStatus('simulated')

    const uptimeTick = window.setInterval(() => {
      if (cancelledRef.current) { window.clearInterval(uptimeTick); return }
      const tickNow = Date.now()
      setAgents((prev) => prev.map((a) => {
        const startMs = startTimesRef.current[a.id] ?? tickNow
        const bump = a.isProcessing && Math.random() < 0.33 ? 1 : 0
        return { ...a, uptimeSeconds: Math.floor((tickNow - startMs) / 1000), processedCount: a.processedCount + bump, lastActivity: bump > 0 ? new Date(tickNow) : a.lastActivity }
      }))
      setQueue((prev) => {
        const d = Math.random() < 0.5 ? 1 : -1
        return { ...prev, length: Math.max(0, Math.min(30, prev.length + d)) }
      })
      // Simulate mild API response time fluctuation
      setHealth((prev) => {
        const newTime = Math.round(80 + Math.random() * 140)
        const times = [...prev.responseTimes, newTime].slice(-100)
        return { ...prev, responseTimes: times, cpu: Math.max(10, Math.min(90, (prev.cpu ?? 30) + Math.round((Math.random() - 0.5) * 6))) }
      })
    }, 1000)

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
  // Mount effect
  // ------------------------------------------------------------------

  useEffect(() => {
    cancelledRef.current = false
    let simCleanup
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
      const now = Date.now()
      startTimesRef.current = { observer: now - 9240 * 1000, risk: now - 5400 * 1000, forensic: now - 3180 * 1000 }
      setAgents((prev) => prev.map((a) => ({
        ...a, status: 'running', isProcessing: true,
        processedCount: a.id === 'observer' ? 1842 : a.id === 'risk' ? 1204 : 387,
        lastActivity: new Date(now - 15000),
      })))
      setQueue({ length: 12, ratePerMin: 45 })
      setHealth({ responseTimes: Array.from({ length: 30 }, () => Math.round(80 + Math.random() * 120)), cpu: null, memory: null, mongodb: true, chromadb: true })
      getAgentStatus()
        .then((data) => {
          if (data?.agents?.length) {
            setAgents((prev) =>
              prev.map((a) => {
                const match = data.agents.find((item) => item.id === a.id)
                if (match) {
                  return {
                    ...a,
                    status: match.status,
                    isProcessing: match.is_processing,
                    processedCount: match.processed_count,
                    uptimeSeconds: match.uptime_seconds,
                    lastActivity: match.last_activity ? new Date(match.last_activity * 1000) : a.lastActivity,
                  }
                }
                return a
              }),
            )
          }
          if (data?.queue) {
            setQueue({
              length: data.queue.length ?? 12,
              ratePerMin: data.queue.rate_per_min ?? 45,
            })
          }
        })
        .catch(() => {})

      getHealth()
        .then((h) => {
          if (h) {
            setHealth((prev) => ({
              ...prev,
              cpu: h.cpu ?? prev.cpu,
              memory: h.memory ?? prev.memory,
              mongodb: h.mongodb ?? (h.database === 'connected'),
              chromadb: h.chromadb ?? prev.chromadb,
            }))
          }
        })
        .catch(() => {})

      const uptimeTick = window.setInterval(() => {
        if (cancelledRef.current) { window.clearInterval(uptimeTick); return }
        const tickNow = Date.now()
        setAgents((prev) => prev.map((a) => ({ ...a, uptimeSeconds: Math.floor((tickNow - (startTimesRef.current[a.id] ?? tickNow)) / 1000) })))
      }, 1000)
    }
    ws.onmessage = (e) => handleWsMessage(e.data)
    ws.onerror = () => {}
    ws.onclose = () => {
      if (cancelledRef.current) return
      if (!hasOpened) {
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

  // ------------------------------------------------------------------
  // Agent control handlers
  // ------------------------------------------------------------------

  function handleControlRequest(agent, action) {
    setControlPending({ agent, action })
  }

  async function handleControlConfirm() {
    if (!controlPending) return
    const { agent, action } = controlPending
    setControlLoading(true)

    try {
      const updated = await controlAgent(agent.id, action).catch(() => null)

      const actionLabel = { start: 'started', stop: 'stopped', restart: 'restarted' }
      appendLog(makeLogEntry({
        agentId: agent.id, agentName: agent.name,
        action: action.toUpperCase(),
        details: `${agent.name} ${actionLabel[action]} via control panel`,
        severity: action === 'stop' ? SEVERITY.warning : SEVERITY.info,
      }))

      setAgents((prev) => prev.map((a) => {
        if (a.id !== agent.id) return a
        if (updated) {
          return {
            ...a,
            status: updated.status,
            isProcessing: updated.is_processing,
            processedCount: updated.processed_count ?? a.processedCount,
            lastActivity: updated.last_activity ? new Date(updated.last_activity * 1000) : new Date(),
          }
        }
        if (action === 'stop')    return { ...a, status: 'idle', isProcessing: false }
        if (action === 'start')   return { ...a, status: 'running', isProcessing: true }
        if (action === 'restart') return { ...a, status: 'running', isProcessing: true, lastActivity: new Date() }
        return a
      }))

      if (action === 'restart') {
        startTimesRef.current[agent.id] = Date.now()
      }
    } finally {
      setControlLoading(false)
      setControlPending(null)
    }
  }

  // ------------------------------------------------------------------
  // Render
  // ------------------------------------------------------------------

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
              Live status, controls, processing queue, system health, and real-time activity log
              for all three AEGIS agents.
            </p>
          </div>
          <div className="grid size-12 place-items-center rounded-lg bg-success-50 text-success-700 dark:bg-success-950 dark:text-success-100">
            <Power size={24} aria-hidden="true" />
          </div>
        </div>
      </Card>

      {!isConnected ? (
        <ConnectingState />
      ) : (
        <>
          {/* agent cards + controls */}
          <section aria-label="Agent status and controls">
            <h2 className="mb-3 text-sm font-semibold uppercase tracking-[0.15em] text-slate-500 dark:text-slate-400">
              Agent status
            </h2>
            <div className="grid gap-4 md:grid-cols-3">
              {agents.map((agent) => (
                <AgentCard key={agent.id} agent={agent} onControl={handleControlRequest} />
              ))}
            </div>
          </section>

          {/* processing queue */}
          <ProcessingQueue queue={queue} />

          {/* system health */}
          <SystemHealth health={health} />

          {/* activity log */}
          <ActivityLog entries={logEntries} wsStatus={wsStatus} />
        </>
      )}

      {/* confirmation modal */}
      <ControlModal
        open={!!controlPending}
        pending={controlPending}
        onClose={() => !controlLoading && setControlPending(null)}
        onConfirm={handleControlConfirm}
      />
    </div>
  )
}

export default MonitorPage
