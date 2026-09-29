import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Activity,
  AlertTriangle,
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  AtSign,
  Bell,
  CheckCircle2,
  ChevronDown,
  Clock,
  ExternalLink,
  Gauge,
  Globe,
  Mail,
  RefreshCw,
  Send,
  ShieldAlert,
  WifiOff,
  Zap,
} from 'lucide-react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Badge, Button, Card, Modal } from '../components/index.js'
import { useAlertStore } from '../hooks/useAlertStore.jsx'
import {
  getDashboardHeatmap,
  getDashboardStats,
  getDashboardThreats,
  getDashboardTrends,
} from '../services/api.js'
import { classNames } from '../utils/classNames.js'

// ---------------------------------------------------------------------------
// Constants & Color Definitions
// ---------------------------------------------------------------------------

const WS_URL = `${window.location.protocol === 'https:' ? 'wss' : 'ws'}://${window.location.hostname}:8000/ws/alerts`

const RISK_COLORS = {
  LOW: '#10b981', // green-500
  MEDIUM: '#f59e0b', // amber-500
  HIGH: '#f97316', // orange-500
  CRITICAL: '#ef4444', // red-500
}

const DEFAULT_HEATMAP_DATA = {
  topic: [
    { label: 'Disinformation', 'North America': 42, Europe: 54, APAC: 66, 'Middle East': 48, LATAM: 28 },
    { label: 'Phishing', 'North America': 61, Europe: 58, APAC: 72, 'Middle East': 64, LATAM: 46 },
    { label: 'Propaganda', 'North America': 39, Europe: 70, APAC: 52, 'Middle East': 60, LATAM: 36 },
    { label: 'Botnet', 'North America': 48, Europe: 46, APAC: 78, 'Middle East': 56, LATAM: 44 },
    { label: 'Brand Abuse', 'North America': 31, Europe: 34, APAC: 44, 'Middle East': 40, LATAM: 30 },
  ],
  region: [
    { label: 'North America', Disinformation: 42, Phishing: 61, Propaganda: 39, Botnet: 48, 'Brand Abuse': 31 },
    { label: 'Europe', Disinformation: 54, Phishing: 58, Propaganda: 70, Botnet: 46, 'Brand Abuse': 34 },
    { label: 'APAC', Disinformation: 66, Phishing: 72, Propaganda: 52, Botnet: 78, 'Brand Abuse': 44 },
    { label: 'Middle East', Disinformation: 48, Phishing: 64, Propaganda: 60, Botnet: 56, 'Brand Abuse': 40 },
    { label: 'LATAM', Disinformation: 28, Phishing: 46, Propaganda: 36, Botnet: 44, 'Brand Abuse': 30 },
  ],
}

const INITIAL_BASELINE_THREATS = [
  {
    id: 'th-9081',
    source: 'telegram',
    content: 'Coordinated bot accounts disseminating fabricated missile strike reports across regional channels.',
    risk_score: 0.94,
    intent: 'DISINFORMATION',
    attribution: 'APT-28 / FANCY BEAR',
    status: 'open',
    created_at: new Date(Date.now() - 3 * 60 * 1000).toISOString(),
    agent_decisions: [
      { agent_name: 'Observer Agent', action: 'INGEST', timestamp: new Date(Date.now() - 3 * 60 * 1000).toISOString() },
      { agent_name: 'Risk Agent', action: 'SCORE', timestamp: new Date(Date.now() - 2.8 * 60 * 1000).toISOString() },
      { agent_name: 'Forensic Agent', action: 'FINGERPRINT', timestamp: new Date(Date.now() - 2.5 * 60 * 1000).toISOString() },
    ],
  },
  {
    id: 'th-9082',
    source: 'twitter',
    content: 'Phishing campaign targeting energy infrastructure operators with forged credential verification portals.',
    risk_score: 0.88,
    intent: 'PHISHING',
    attribution: 'SANDWORM / CLUSTER-4',
    status: 'open',
    created_at: new Date(Date.now() - 8 * 60 * 1000).toISOString(),
    agent_decisions: [
      { agent_name: 'Observer Agent', action: 'INGEST', timestamp: new Date(Date.now() - 8 * 60 * 1000).toISOString() },
      { agent_name: 'Risk Agent', action: 'SCORE', timestamp: new Date(Date.now() - 7.5 * 60 * 1000).toISOString() },
    ],
  },
  {
    id: 'th-9083',
    source: 'email',
    content: 'Spoofed humanitarian NGO press release containing manipulative statistical framing regarding border flows.',
    risk_score: 0.72,
    intent: 'PROPAGANDA',
    attribution: 'GHOSTWRITER',
    status: 'open',
    created_at: new Date(Date.now() - 17 * 60 * 1000).toISOString(),
    agent_decisions: [
      { agent_name: 'Observer Agent', action: 'INGEST', timestamp: new Date(Date.now() - 17 * 60 * 1000).toISOString() },
      { agent_name: 'Risk Agent', action: 'INTENT', timestamp: new Date(Date.now() - 16.5 * 60 * 1000).toISOString() },
    ],
  },
  {
    id: 'th-9084',
    source: 'telegram',
    content: 'Deepfake synthetic audio clip imitating defense official claiming imminent mobilization.',
    risk_score: 0.91,
    intent: 'DISINFORMATION',
    attribution: 'STORM-1099',
    status: 'open',
    created_at: new Date(Date.now() - 29 * 60 * 1000).toISOString(),
    agent_decisions: [
      { agent_name: 'Observer Agent', action: 'INGEST', timestamp: new Date(Date.now() - 29 * 60 * 1000).toISOString() },
      { agent_name: 'Risk Agent', action: 'SCORE', timestamp: new Date(Date.now() - 28.5 * 60 * 1000).toISOString() },
      { agent_name: 'Forensic Agent', action: 'STYLOMETRY', timestamp: new Date(Date.now() - 28 * 60 * 1000).toISOString() },
    ],
  },
  {
    id: 'th-9085',
    source: 'web',
    content: 'Syndicated narrative cluster mirroring state-sponsored tabloid content on non-indexed domains.',
    risk_score: 0.55,
    intent: 'NARRATIVE AMPLIFICATION',
    attribution: 'PRO-RU CLUSTER',
    status: 'open',
    created_at: new Date(Date.now() - 42 * 60 * 1000).toISOString(),
    agent_decisions: [
      { agent_name: 'Observer Agent', action: 'INGEST', timestamp: new Date(Date.now() - 42 * 60 * 1000).toISOString() },
      { agent_name: 'Risk Agent', action: 'SCORE', timestamp: new Date(Date.now() - 41 * 60 * 1000).toISOString() },
    ],
  },
  {
    id: 'th-9086',
    source: 'twitter',
    content: 'Automated engagement swarm amplifying disputed election polling metrics using synchronized hashtags.',
    risk_score: 0.62,
    intent: 'PROPAGANDA',
    attribution: 'DOMESTIC INFLUENCE NETWORK',
    status: 'open',
    created_at: new Date(Date.now() - 55 * 60 * 1000).toISOString(),
    agent_decisions: [
      { agent_name: 'Observer Agent', action: 'INGEST', timestamp: new Date(Date.now() - 55 * 60 * 1000).toISOString() },
      { agent_name: 'Risk Agent', action: 'SCORE', timestamp: new Date(Date.now() - 54 * 60 * 1000).toISOString() },
    ],
  },
]

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function formatRelativeTime(dateString) {
  if (!dateString) return 'Just now'
  const date = new Date(dateString)
  const diffSeconds = Math.max(0, Math.floor((Date.now() - date.getTime()) / 1000))
  if (diffSeconds < 60) return `${diffSeconds}s ago`
  const diffMinutes = Math.floor(diffSeconds / 60)
  if (diffMinutes < 60) return `${diffMinutes}m ago`
  const diffHours = Math.floor(diffMinutes / 60)
  if (diffHours < 24) return `${diffHours}h ago`
  return date.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
}

function getSourceMeta(source) {
  const norm = String(source || '').toLowerCase()
  if (norm.includes('telegram')) {
    return {
      icon: Send,
      label: 'Telegram',
      badgeColor: 'border-sky-200 bg-sky-50 text-sky-700 dark:border-sky-800 dark:bg-sky-950/60 dark:text-sky-300',
    }
  }
  if (norm.includes('twitter') || norm.includes('x')) {
    return {
      icon: AtSign,
      label: 'Twitter / X',
      badgeColor: 'border-slate-200 bg-slate-100 text-slate-800 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200',
    }
  }
  if (norm.includes('email') || norm.includes('mail')) {
    return {
      icon: Mail,
      label: 'Email Ingest',
      badgeColor: 'border-amber-200 bg-amber-50 text-amber-700 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-300',
    }
  }
  return {
    icon: Globe,
    label: 'Web Feed',
    badgeColor: 'border-primary-200 bg-primary-50 text-primary-700 dark:border-primary-800 dark:bg-primary-950/60 dark:text-primary-300',
  }
}

function getRiskCategory(rawScore) {
  const score = typeof rawScore === 'number' ? (rawScore <= 1 ? Math.round(rawScore * 100) : Math.round(rawScore)) : 0
  if (score >= 90) return { category: 'CRITICAL', variant: 'danger', score, color: RISK_COLORS.CRITICAL }
  if (score >= 70) return { category: 'HIGH', variant: 'danger', score, color: RISK_COLORS.HIGH }
  if (score >= 30) return { category: 'MEDIUM', variant: 'warning', score, color: RISK_COLORS.MEDIUM }
  return { category: 'LOW', variant: 'success', score, color: RISK_COLORS.LOW }
}

function getHeatColor(value, maxValue = 100) {
  const normalized = Math.min(Math.max(value / maxValue, 0), 1)
  const hue = 120 - normalized * 120
  return `hsla(${hue}, 68%, ${45 + normalized * 12}%, 0.9)`
}

function normalizeHeatmapPayload(rawHeatmap, defaultMode = 'topic') {
  if (!rawHeatmap) return DEFAULT_HEATMAP_DATA[defaultMode]

  if (Array.isArray(rawHeatmap)) {
    const [firstEntry] = rawHeatmap
    if (firstEntry && typeof firstEntry === 'object' && Array.isArray(firstEntry.values)) {
      return rawHeatmap
    }
    return rawHeatmap
  }

  if (Array.isArray(rawHeatmap.data)) return rawHeatmap.data
  if (Array.isArray(rawHeatmap.topic)) return rawHeatmap.topic
  if (Array.isArray(rawHeatmap.region)) return rawHeatmap.region
  if (Array.isArray(rawHeatmap.rows)) return rawHeatmap.rows

  return DEFAULT_HEATMAP_DATA[defaultMode]
}

function normalizeTrendSeries(rawTrends) {
  if (!rawTrends) return []

  if (Array.isArray(rawTrends)) {
    return rawTrends.filter((entry) => entry && typeof entry === 'object')
  }

  if (Array.isArray(rawTrends.data)) return rawTrends.data
  if (Array.isArray(rawTrends.trends)) return rawTrends.trends

  return []
}

// ---------------------------------------------------------------------------
// Animated Counter Component
// ---------------------------------------------------------------------------

function AnimatedCounter({ duration = 1000, formatter = (v) => Math.round(v), value }) {
  const [displayValue, setDisplayValue] = useState(0)

  useEffect(() => {
    let startTimestamp = null
    const endValue = Number(value) || 0
    let animationFrameId

    const step = (timestamp) => {
      if (!startTimestamp) startTimestamp = timestamp
      const progress = Math.min((timestamp - startTimestamp) / duration, 1)
      const eased = 1 - Math.pow(1 - progress, 3)
      const current = endValue * eased
      setDisplayValue(current)

      if (progress < 1) {
        animationFrameId = requestAnimationFrame(step)
      } else {
        setDisplayValue(endValue)
      }
    }

    animationFrameId = requestAnimationFrame(step)
    return () => cancelAnimationFrame(animationFrameId)
  }, [value, duration])

  return <span>{formatter(displayValue)}</span>
}

// ---------------------------------------------------------------------------
// Stat Card Component
// ---------------------------------------------------------------------------

function StatCard({
  accentColor = 'primary',
  formatter,
  icon: Icon,
  title,
  trend,
  trendLabel,
  trendUpIsGood = false,
  value,
}) {
  const isPositive = trend >= 0
  const isBeneficial = trendUpIsGood ? isPositive : !isPositive

  const colorVariants = {
    primary: 'bg-primary-50 text-primary-600 dark:bg-primary-950 dark:text-primary-400',
    danger: 'bg-danger-50 text-danger-600 dark:bg-danger-950 dark:text-danger-400',
    warning: 'bg-warning-50 text-warning-600 dark:bg-warning-950 dark:text-warning-400',
    success: 'bg-success-50 text-success-600 dark:bg-success-950 dark:text-success-400',
  }

  return (
    <Card className="relative overflow-hidden transition hover:shadow-panel">
      <div className="flex items-center justify-between">
        <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
          {title}
        </p>
        <div
          className={classNames(
            'grid size-10 place-items-center rounded-lg',
            colorVariants[accentColor] || colorVariants.primary,
          )}
        >
          <Icon size={20} />
        </div>
      </div>

      <div className="mt-4 flex items-baseline gap-2">
        <h3 className="text-3xl font-extrabold tracking-tight">
          <AnimatedCounter formatter={formatter} value={value} />
        </h3>
      </div>

      <div className="mt-3 flex items-center gap-2 text-xs font-medium">
        <span
          className={classNames(
            'inline-flex items-center gap-0.5 rounded px-1.5 py-0.5 font-bold',
            isBeneficial
              ? 'bg-success-50 text-success-700 dark:bg-success-950 dark:text-success-300'
              : 'bg-danger-50 text-danger-700 dark:bg-danger-950 dark:text-danger-300',
          )}
        >
          {isPositive ? <ArrowUpRight size={13} /> : <ArrowDownRight size={13} />}
          {Math.abs(trend)}%
        </span>
        <span className="text-slate-500 dark:text-slate-400">{trendLabel}</span>
      </div>
    </Card>
  )
}

// ---------------------------------------------------------------------------
// Threat Detail Modal Component
// ---------------------------------------------------------------------------

function ThreatDetailModal({ isOpen, onClose, onEscalate, threat }) {
  if (!threat) return null

  const risk = getRiskCategory(threat.risk_score)
  const source = getSourceMeta(threat.source)
  const SourceIcon = source.icon

  return (
    <Modal
      actions={
        <div className="flex gap-2">
          {threat.status !== 'escalated' && (
            <Button
              onClick={() => {
                onEscalate(threat)
                onClose()
              }}
              variant="danger"
            >
              <Zap size={16} />
              Escalate Alert
            </Button>
          )}
          <Button onClick={onClose} variant="secondary">
            Close
          </Button>
        </div>
      }
      isOpen={isOpen}
      onClose={onClose}
      title="Threat Investigation Report"
    >
      <div className="space-y-4">
        {/* Header Badges */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-3 dark:border-slate-800">
          <div className="flex items-center gap-2">
            <span
              className={classNames(
                'inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-xs font-semibold',
                source.badgeColor,
              )}
            >
              <SourceIcon size={14} />
              {source.label}
            </span>
            <span className="font-mono text-xs text-slate-500">#{threat.id}</span>
          </div>
          <Badge variant={risk.variant}>{risk.category} RISK ({risk.score}/100)</Badge>
        </div>

        {/* Content text */}
        <div>
          <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">Flagged Content</h4>
          <p className="mt-1.5 rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm leading-6 text-slate-800 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-200">
            {threat.content}
          </p>
        </div>

        {/* Threat Intelligence Attributes */}
        <div className="grid grid-cols-2 gap-3 text-xs">
          <div className="rounded-lg border border-slate-200 p-3 dark:border-slate-800">
            <span className="font-semibold text-slate-500">Detected Intent</span>
            <p className="mt-1 font-bold text-slate-900 dark:text-slate-100">{threat.intent || 'UNCLASSIFIED'}</p>
          </div>
          <div className="rounded-lg border border-slate-200 p-3 dark:border-slate-800">
            <span className="font-semibold text-slate-500">Attribution Group</span>
            <p className="mt-1 font-bold text-slate-900 dark:text-slate-100">
              {threat.attribution || 'UNRESOLVED'}
            </p>
          </div>
        </div>

        {/* Agent Decisions Pipeline */}
        <div>
          <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">Orchestration Decisions</h4>
          <div className="mt-2 space-y-2">
            {threat.agent_decisions && threat.agent_decisions.length > 0 ? (
              threat.agent_decisions.map((dec, idx) => (
                <div
                  className="flex items-center justify-between rounded border border-slate-100 bg-slate-50 px-3 py-2 text-xs dark:border-slate-800 dark:bg-slate-950"
                  key={idx}
                >
                  <span className="font-semibold text-primary-600 dark:text-primary-400">
                    {dec.agent_name}
                  </span>
                  <span className="font-mono text-slate-500">{dec.action}</span>
                  <span className="text-slate-400">{formatRelativeTime(dec.timestamp)}</span>
                </div>
              ))
            ) : (
              <p className="text-xs text-slate-500">Single-pass automated inspection.</p>
            )}
          </div>
        </div>
      </div>
    </Modal>
  )
}

// ---------------------------------------------------------------------------
// Main Dashboard Page
// ---------------------------------------------------------------------------

function DashboardPage() {
  const [threats, setThreats] = useState(INITIAL_BASELINE_THREATS)
  const [expandedThreatId, setExpandedThreatId] = useState(null)
  const [selectedThreatModal, setSelectedThreatModal] = useState(null)
  const [wsConnected, setWsConnected] = useState(false)
  const [isLoading, setIsLoading] = useState(true)
  const [statsError, setStatsError] = useState('')
  const [granularity, setGranularity] = useState('hourly') // hourly, daily, weekly
  const [trendView, setTrendView] = useState('total') // total, severity, source
  const [trendData, setTrendData] = useState([])
  const [feedFilter, setFeedFilter] = useState('all') // all, high, escalated
  const [heatmapMode, setHeatmapMode] = useState('topic') // topic or region
  const [heatmapFilter, setHeatmapFilter] = useState('')
  const [heatmapData, setHeatmapData] = useState(DEFAULT_HEATMAP_DATA.topic)
  const [heatmapError, setHeatmapError] = useState('')
  const [trendSeries, setTrendSeries] = useState([])
  const [trendRange, setTrendRange] = useState({
    start: (() => {
      const date = new Date()
      date.setDate(date.getDate() - 6)
      return date.toISOString().slice(0, 10)
    })(),
    end: new Date().toISOString().slice(0, 10),
  })
  const [acknowledgedAlerts, setAcknowledgedAlerts] = useState(new Set())

  const { pushCritical } = useAlertStore()
  const wsRef = useRef(null)

  // -------------------------------------------------------------------------
  // 1. Initial REST API Fetch
  // -------------------------------------------------------------------------

  const fetchDashboardData = useCallback(async () => {
    setIsLoading(true)
    setStatsError('')

    try {
      const [statsData, threatsData, trendsData] = await Promise.allSettled([
        getDashboardStats(),
        getDashboardThreats(50),
        getDashboardTrends(granularity),
      ])

      if (threatsData.status === 'fulfilled' && Array.isArray(threatsData.value) && threatsData.value.length > 0) {
        setThreats(threatsData.value)
      }

      if (trendsData.status === 'fulfilled') {
        const nextTrendSeries = normalizeTrendSeries(trendsData.value)
        if (nextTrendSeries.length > 0) {
          setTrendSeries(nextTrendSeries)
        }
      }

      if (
        statsData.status === 'rejected' &&
        threatsData.status === 'rejected' &&
        trendsData.status === 'rejected'
      ) {
        setStatsError('Backend dashboard services offline. Showing local live stream.')
      }
    } catch (err) {
      setStatsError(err.message || 'Unable to sync dashboard telemetry.')
    } finally {
      setIsLoading(false)
    }
  }, [granularity])

  useEffect(() => {
    let isMounted = true

    async function initializeDashboard() {
      try {
        const [statsData, threatsData, trendsData, heatmapDataResult] = await Promise.allSettled([
          getDashboardStats(),
          getDashboardThreats(50),
          getDashboardTrends(granularity),
          getDashboardHeatmap(),
        ])

        if (!isMounted) return

        if (threatsData.status === 'fulfilled' && Array.isArray(threatsData.value) && threatsData.value.length > 0) {
          setThreats(threatsData.value)
        }
        if (trendsData.status === 'fulfilled' && Array.isArray(trendsData.value?.trends)) {
          setTrendData(trendsData.value.trends)
        }

        if (trendsData.status === 'fulfilled') {
          const nextTrendSeries = normalizeTrendSeries(trendsData.value)
          if (nextTrendSeries.length > 0) {
            setTrendSeries(nextTrendSeries)
          }
        }

        if (heatmapDataResult.status === 'fulfilled') {
          const nextHeatmap = normalizeHeatmapPayload(heatmapDataResult.value, heatmapMode)
          if (nextHeatmap && nextHeatmap.length) {
            setHeatmapData(nextHeatmap)
          }
        } else {
          setHeatmapError('Heatmap backend unavailable. Showing local density fallback.')
        }

        if (
          statsData.status === 'rejected' &&
          threatsData.status === 'rejected' &&
          trendsData.status === 'rejected'
        ) {
          setStatsError('Backend dashboard services offline. Showing local live stream.')
        }
      } catch (err) {
        if (isMounted) {
          setStatsError(err.message || 'Unable to sync dashboard telemetry.')
          setHeatmapError('Heatmap backend unavailable. Showing local density fallback.')
        }
      } finally {
        if (isMounted) {
          setIsLoading(false)
        }
      }
    }

    initializeDashboard()

    return () => {
      isMounted = false
    }
  }, [heatmapMode, granularity])

  // -------------------------------------------------------------------------
  // 2. Live WebSocket Integration
  // -------------------------------------------------------------------------

  useEffect(() => {
    let reconnectTimeout = null
    let socket = null

    function connect() {
      try {
        socket = new WebSocket(WS_URL)
        wsRef.current = socket

        socket.onopen = () => {
          setWsConnected(true)
        }

        socket.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data)

            // When a log or threat message arrives, dynamically synthesize an incoming threat
            if (data.type === 'threat') {
              setThreats((prev) => [
                {
                  ...data,
                  id: data.id || `th-${Date.now()}`,
                  created_at: data.created_at || new Date().toISOString(),
                  isNew: true,
                },
                ...prev.slice(0, 49),
              ])
            } else if (data.type === 'log' && (data.severity === 'critical' || data.severity === 'warning')) {
              const newThreat = {
                id: `th-${Date.now().toString().slice(-4)}`,
                source: data.agentId === 'observer' ? 'telegram' : data.agentId === 'risk' ? 'twitter' : 'web',
                content: data.details,
                risk_score: data.severity === 'critical' ? 0.92 : 0.76,
                intent: data.action === 'INTENT' ? 'DISINFORMATION' : 'SUSPICIOUS PROPAGANDA',
                attribution: data.severity === 'critical' ? 'CLUSTER-4' : 'ANALYSIS IN PROGRESS',
                status: 'open',
                created_at: new Date().toISOString(),
                agent_decisions: [
                  {
                    agent_name: data.agentName || 'Agent Telemetry',
                    action: data.action,
                    timestamp: new Date().toISOString(),
                  },
                ],
                isNew: true,
              }

              setThreats((prev) => [newThreat, ...prev.slice(0, 49)])
            }
          } catch {
            // ignore non-json messages
          }
        }

        socket.onclose = () => {
          setWsConnected(false)
          reconnectTimeout = setTimeout(connect, 4000)
        }

        socket.onerror = () => {
          socket.close()
        }
      } catch {
        setWsConnected(false)
        reconnectTimeout = setTimeout(connect, 5000)
      }
    }

    connect()

    return () => {
      if (reconnectTimeout) clearTimeout(reconnectTimeout)
      if (wsRef.current) wsRef.current.close()
    }
  }, [])

  // -------------------------------------------------------------------------
  // 3. Computed Aggregate Statistics
  // -------------------------------------------------------------------------

  const activeThreats = useMemo(() => threats.filter((t) => t.status !== 'dismissed'), [threats])

  const stats = useMemo(() => {
    const totalThreats = activeThreats.length
    const totalScoreSum = activeThreats.reduce(
      (acc, t) => acc + (t.risk_score <= 1 ? t.risk_score * 100 : t.risk_score),
      0,
    )
    const avgScore = activeThreats.length > 0 ? Math.round(totalScoreSum / activeThreats.length) : 0
    const threatsPerHour = activeThreats.length > 0 ? Math.max(4, Math.round(activeThreats.length * 2.8)) : 0
    const activeAlerts = activeThreats.filter(
      (t) => (t.risk_score >= 0.7 || t.status === 'escalated') && t.status !== 'dismissed',
    ).length

    return {
      activeAlerts,
      avgScore,
      threatsPerHour,
      totalThreats,
    }
  }, [activeThreats])

  // -------------------------------------------------------------------------
  // 4. Computed Risk Distribution Data (Recharts Pie)
  // -------------------------------------------------------------------------

  const riskDistributionData = useMemo(() => {
    let low = 0
    let medium = 0
    let high = 0
    let critical = 0

    activeThreats.forEach((t) => {
      const cat = getRiskCategory(t.risk_score).category
      if (cat === 'CRITICAL') critical++
      else if (cat === 'HIGH') high++
      else if (cat === 'MEDIUM') medium++
      else low++
    })

    const total = activeThreats.length || 1

    return [
      { name: 'LOW', value: low, percent: Math.round((low / total) * 100), color: RISK_COLORS.LOW },
      { name: 'MEDIUM', value: medium, percent: Math.round((medium / total) * 100), color: RISK_COLORS.MEDIUM },
      { name: 'HIGH', value: high, percent: Math.round((high / total) * 100), color: RISK_COLORS.HIGH },
      { name: 'CRITICAL', value: critical, percent: Math.round((critical / total) * 100), color: RISK_COLORS.CRITICAL },
    ]
  }, [activeThreats])

  // -------------------------------------------------------------------------
  // 5. Computed Temporal Trend Data (Recharts Area)
  // -------------------------------------------------------------------------

  const temporalTrendData = useMemo(() => {
    if (trendSeries.length > 0) {
      return trendSeries.map((point) => ({
        time: point.time || point.label || point.bucket || point.date || 'N/A',
        total: Number(point.total || point.count || 0),
        critical: Number(point.critical || 0),
        high: Number(point.high || 0),
        telegram: Number(point.telegram || 0),
        twitter: Number(point.twitter || 0),
      }))
    }

    const startDate = new Date(trendRange.start)
    const endDate = new Date(trendRange.end)
    const safeEndDate = Number.isNaN(endDate.getTime()) ? new Date() : endDate
    const safeStartDate = Number.isNaN(startDate.getTime()) ? new Date(safeEndDate) : startDate

    const startMs = safeStartDate.getTime()
    const endMs = safeEndDate.getTime()
    const totalDays = Math.max(1, Math.ceil((endMs - startMs) / 86400000) + 1)

    const dayNames = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
    const regionData = []

    if (granularity === 'daily') {
      for (let index = 0; index < totalDays; index += 1) {
        const date = new Date(startMs)
        date.setDate(date.getDate() + index)
        const label = `${dayNames[date.getDay()]} ${date.getDate()}`
        const multiplier = 1 + index * 0.08
        regionData.push({
          time: label,
          total: Math.round((28 + index * 4) * multiplier),
          critical: Math.round((7 + index * 1.1) * multiplier),
          high: Math.round((12 + index * 1.5) * multiplier),
          telegram: Math.round((14 + index * 1.8) * multiplier),
          twitter: Math.round((9 + index * 1.2) * multiplier),
        })
      }
      return regionData
    }

    if (granularity === 'weekly') {
      const weeks = []
      const totalWeeks = Math.max(4, Math.min(12, totalDays / 7))
      for (let week = 0; week < totalWeeks; week += 1) {
        const weekNumber = week + 1
        const base = 220 + week * 36
        weeks.push({
          time: `W${weekNumber}`,
          total: base + week * 12,
          critical: Math.round((base * 0.22) + week * 3),
          high: Math.round((base * 0.34) + week * 5),
          telegram: Math.round((base * 0.39) + week * 6),
          twitter: Math.round((base * 0.27) + week * 4),
        })
      }
      return weeks
    }

    const hourlyPoints = []
    const segments = Math.min(24, Math.max(8, totalDays))
    for (let hour = 0; hour < segments; hour += 1) {
      const phase = hour / Math.max(1, segments - 1)
      hourlyPoints.push({
        time: `${String(Math.floor(hour * 24 / segments)).padStart(2, '0')}:00`,
        total: Math.max(5, Math.round((18 + phase * 32 + (hour % 3) * 6) * (1 + threats.length / 18))),
        critical: Math.max(2, Math.round((4 + phase * 11) * (1 + threats.length / 24))),
        high: Math.max(3, Math.round((8 + phase * 15) * (1 + threats.length / 22))),
        telegram: Math.max(4, Math.round((10 + phase * 18) * (1 + threats.length / 16))),
        twitter: Math.max(2, Math.round((7 + phase * 13) * (1 + threats.length / 18))),
      })
    }
    return hourlyPoints
  }, [granularity, threats.length, trendRange, trendSeries])

  // -------------------------------------------------------------------------
  // 6. Threat Action Handlers
  // -------------------------------------------------------------------------

  function handleDismissThreat(threatId) {
    setThreats((prev) => prev.filter((t) => t.id !== threatId))
  }

  function handleEscalateThreat(threat) {
    setThreats((prev) =>
      prev.map((t) => (t.id === threat.id ? { ...t, status: 'escalated' } : t)),
    )
    pushCritical(`Threat #${threat.id} escalated: ${threat.content.slice(0, 50)}...`)
  }

  const filteredThreats = useMemo(() => {
    const visibleThreats = threats.filter((t) => t.status !== 'dismissed')

    if (feedFilter === 'high') {
      return visibleThreats.filter((t) => t.risk_score >= 0.7)
    }
    if (feedFilter === 'escalated') {
      return visibleThreats.filter((t) => t.status === 'escalated')
    }
    if (heatmapFilter) {
      const normalizedFilter = heatmapFilter.toLowerCase()
      return visibleThreats.filter((t) => {
        const matchString = `${t.intent || ''} ${t.attribution || ''} ${t.source || ''}`.toLowerCase()
        return matchString.includes(normalizedFilter)
      })
    }
    return visibleThreats
  }, [feedFilter, heatmapFilter, threats])

  const heatmapMatrix = useMemo(() => {
    const rows = heatmapMode === 'topic' ? DEFAULT_HEATMAP_DATA.topic : DEFAULT_HEATMAP_DATA.region
    const sourceData = normalizeHeatmapPayload(heatmapData, heatmapMode)
    const activeRows = sourceData && sourceData.length ? sourceData : rows

    const rowLabels = activeRows.map((row) => String(row.label || row.topic || row.region || row.name || 'Unknown'))
    const columnLabels = Array.from(
      new Set(
        activeRows.flatMap((row) =>
          Object.keys(row).filter((key) => !['label', 'topic', 'region', 'name', 'value'].includes(key)),
        ),
      ),
    )

    const xValues = columnLabels.length ? columnLabels : ['North America', 'Europe', 'APAC', 'Middle East', 'LATAM']
    const yValues = rowLabels.length ? rowLabels : ['Disinformation', 'Phishing', 'Propaganda', 'Botnet', 'Brand Abuse']

    const points = []
    activeRows.forEach((row, yIndex) => {
      xValues.forEach((columnName, xIndex) => {
        const rawValue = row[columnName]
        const numericValue = Number(rawValue)
        if (!Number.isFinite(numericValue)) return
        points.push({
          x: xIndex,
          y: yIndex,
          z: numericValue,
          value: numericValue,
          label: row.label || row.topic || row.region || row.name || columnName,
          columnName,
          rowLabel: yValues[yIndex],
          columnLabel: columnName,
        })
      })
    })

    return {
      points,
      xValues,
      yValues,
      maxValue: Math.max(100, ...points.map((point) => point.value)),
    }
  }, [heatmapData, heatmapMode])

  function handleHeatmapClick(payload) {
    if (!payload?.columnLabel && !payload?.rowLabel) return
    const nextFilter = payload.columnLabel || payload.rowLabel || payload.label
    if (!nextFilter) return
    setHeatmapFilter(nextFilter)
    setFeedFilter('all')
  }

  // -------------------------------------------------------------------------
  // 7. Recent Critical Alerts (Top-5 for alert panel)
  // -------------------------------------------------------------------------

  const recentCriticalAlerts = useMemo(() => {
    return threats
      .filter(
        (t) =>
          t.risk_score >= 0.7 &&
          t.status !== 'dismissed' &&
          !acknowledgedAlerts.has(t.id),
      )
      .sort((a, b) => b.risk_score - a.risk_score)
      .slice(0, 5)
  }, [threats, acknowledgedAlerts])

  function handleAcknowledgeAlert(alertId) {
    setAcknowledgedAlerts((prev) => {
      const next = new Set(prev)
      next.add(alertId)
      return next
    })
    setThreats((prev) => prev.map((t) => (t.id === alertId ? { ...t, status: 'dismissed' } : t)))
  }

  // -------------------------------------------------------------------------
  // Render
  // -------------------------------------------------------------------------

  return (
    <div className="space-y-6">
      {/* Dashboard Top Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-3">
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-danger-600 dark:text-danger-500">
              Intelligence
            </p>
            <span
              className={classNames(
                'inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold',
                wsConnected
                  ? 'bg-success-50 text-success-700 dark:bg-success-950 dark:text-success-300'
                  : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400',
              )}
            >
              {wsConnected ? (
                <>
                  <span className="size-2 animate-pulse rounded-full bg-success-500" />
                  Live Stream Connected
                </>
              ) : (
                <>
                  <WifiOff size={12} />
                  Offline Telemetry
                </>
              )}
            </span>
          </div>
          <h1 className="mt-1 text-2xl font-bold tracking-tight sm:text-3xl">
            Threat Intelligence Dashboard
          </h1>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
            Real-time multi-source threat monitoring, aggregate risk distributions, and temporal trends.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Button
            className="text-xs"
            disabled={isLoading}
            onClick={fetchDashboardData}
            variant="secondary"
          >
            <RefreshCw className={classNames('size-3.5', isLoading && 'animate-spin')} />
            Refresh
          </Button>
        </div>
      </div>

      {statsError && (
        <div className="flex items-center gap-3 rounded-lg border border-warning-200 bg-warning-50 p-3 text-xs text-warning-800 dark:border-warning-800 dark:bg-warning-950/40 dark:text-warning-200">
          <AlertTriangle className="size-4 shrink-0" />
          <span>{statsError}</span>
        </div>
      )}

      {/* TOP ROW: 4 Stat Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          accentColor="danger"
          formatter={(v) => Math.round(v).toLocaleString()}
          icon={ShieldAlert}
          title="Total Threats"
          trend={14.8}
          trendLabel="vs last week"
          trendUpIsGood={false}
          value={stats.totalThreats}
        />
        <StatCard
          accentColor="warning"
          formatter={(v) => `${Math.round(v)}%`}
          icon={Gauge}
          title="Avg Risk Score"
          trend={-3.2}
          trendLabel="vs yesterday"
          trendUpIsGood={true}
          value={stats.avgScore}
        />
        <StatCard
          accentColor="primary"
          formatter={(v) => `${Math.round(v)}/hr`}
          icon={Activity}
          title="Threats / Hour"
          trend={8.4}
          trendLabel="peak ingestion"
          trendUpIsGood={false}
          value={stats.threatsPerHour}
        />
        <StatCard
          accentColor="danger"
          formatter={(v) => Math.round(v)}
          icon={Zap}
          title="Active Alerts"
          trend={2}
          trendLabel="unresolved"
          trendUpIsGood={false}
          value={stats.activeAlerts}
        />
      </div>

      {/* MIDDLE ROW: Split 2 Columns */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left Column (7 cols): Real-Time Threat Feed */}
        <Card className="flex flex-col lg:col-span-7">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b border-slate-200 pb-4 dark:border-slate-800">
            <div>
              <h2 className="text-lg font-bold">Real-Time Threat Feed</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Incoming ingested content with automated risk assessment and attribution
              </p>
            </div>

            <div className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 p-1 dark:border-slate-800 dark:bg-slate-950">
              <button
                className={classNames(
                  'rounded px-2.5 py-1 text-xs font-semibold transition',
                  feedFilter === 'all'
                    ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-800 dark:text-slate-100'
                    : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200',
                )}
                onClick={() => setFeedFilter('all')}
                type="button"
              >
                All ({threats.length})
              </button>
              <button
                className={classNames(
                  'rounded px-2.5 py-1 text-xs font-semibold transition',
                  feedFilter === 'high'
                    ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-800 dark:text-slate-100'
                    : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200',
                )}
                onClick={() => setFeedFilter('high')}
                type="button"
              >
                High / Critical
              </button>
              <button
                className={classNames(
                  'rounded px-2.5 py-1 text-xs font-semibold transition',
                  feedFilter === 'escalated'
                    ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-800 dark:text-slate-100'
                    : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200',
                )}
                onClick={() => setFeedFilter('escalated')}
                type="button"
              >
                Escalated
              </button>
            </div>
          </div>

          {/* Threat List Container */}
          <div className="mt-4 flex-1 space-y-3 overflow-y-auto max-h-[530px] pr-1">
            {filteredThreats.length === 0 ? (
              <div className="grid place-items-center py-12 text-center">
                <CheckCircle2 className="size-10 text-success-500 opacity-80" />
                <p className="mt-3 text-sm font-semibold">No active threats match this filter</p>
                <p className="mt-1 text-xs text-slate-500">Incoming events will appear here in real-time.</p>
              </div>
            ) : (
              filteredThreats.map((threat) => {
                const risk = getRiskCategory(threat.risk_score)
                const source = getSourceMeta(threat.source)
                const SourceIcon = source.icon
                const isExpanded = expandedThreatId === threat.id

                return (
                  <div
                    className={classNames(
                      'group rounded-lg border p-4 transition-all duration-300',
                      threat.isNew
                        ? 'border-primary-400 bg-primary-50/20 dark:border-primary-600/50 dark:bg-primary-950/20 animate-in fade-in'
                        : threat.status === 'escalated'
                          ? 'border-danger-200 bg-danger-50/20 dark:border-danger-800/40 dark:bg-danger-950/20'
                          : 'border-slate-200 bg-white hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900/60 dark:hover:border-slate-700',
                    )}
                    key={threat.id}
                  >
                    {/* Main Row */}
                    <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                      <div className="flex flex-1 items-start gap-3">
                        <span
                          className={classNames(
                            'mt-0.5 inline-grid size-8 shrink-0 place-items-center rounded-lg border',
                            source.badgeColor,
                          )}
                          title={source.label}
                        >
                          <SourceIcon size={16} />
                        </span>

                        <div className="flex-1 min-w-0">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="text-xs font-bold text-slate-900 dark:text-slate-100">
                              {source.label}
                            </span>
                            <span className="text-xs text-slate-400">·</span>
                            <span className="text-xs text-slate-500">
                              {formatRelativeTime(threat.created_at)}
                            </span>
                            {threat.status === 'escalated' && (
                              <Badge className="text-[10px] px-1.5 py-0" variant="danger">
                                ESCALATED
                              </Badge>
                            )}
                          </div>

                          <p className="mt-1 text-sm leading-snug text-slate-700 dark:text-slate-300 line-clamp-2">
                            {threat.content}
                          </p>
                        </div>
                      </div>

                      <div className="flex items-center gap-2 self-start pl-11 sm:pl-0 shrink-0">
                        <Badge variant={risk.variant}>
                          {risk.category} ({risk.score})
                        </Badge>
                        <button
                          aria-label="Expand threat details"
                          className="grid size-7 place-items-center rounded text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800"
                          onClick={() => setExpandedThreatId(isExpanded ? null : threat.id)}
                          type="button"
                        >
                          <ChevronDown
                            className={classNames('size-4 transition-transform duration-200', isExpanded && 'rotate-180')}
                          />
                        </button>
                      </div>
                    </div>

                    {/* Expandable Section */}
                    {isExpanded && (
                      <div className="mt-3.5 border-t border-slate-100 pt-3 text-xs dark:border-slate-800 animate-in fade-in">
                        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 rounded-lg bg-slate-50 p-3 dark:bg-slate-950">
                          <div>
                            <span className="font-semibold text-slate-500">Intent:</span>
                            <span className="ml-1.5 font-bold text-slate-800 dark:text-slate-200">
                              {threat.intent || 'SUSPICIOUS'}
                            </span>
                          </div>
                          <div>
                            <span className="font-semibold text-slate-500">Attribution:</span>
                            <span className="ml-1.5 font-bold text-slate-800 dark:text-slate-200">
                              {threat.attribution || 'UNASSIGNED'}
                            </span>
                          </div>
                        </div>

                        {/* Quick Action Buttons */}
                        <div className="mt-3 flex flex-wrap items-center justify-end gap-2">
                          <Button
                            className="text-xs px-2.5 py-1"
                            onClick={() => setSelectedThreatModal(threat)}
                            variant="secondary"
                          >
                            <ExternalLink size={13} />
                            View Details
                          </Button>
                          {threat.status !== 'escalated' && (
                            <Button
                              className="text-xs px-2.5 py-1"
                              onClick={() => handleEscalateThreat(threat)}
                              variant="danger"
                            >
                              <Zap size={13} />
                              Escalate
                            </Button>
                          )}
                          <Button
                            className="text-xs px-2.5 py-1 text-slate-500 hover:text-slate-700"
                            onClick={() => handleDismissThreat(threat.id)}
                            variant="ghost"
                          >
                            Dismiss
                          </Button>
                        </div>
                      </div>
                    )}
                  </div>
                )
              })
            )}
          </div>
        </Card>

        {/* Right Column (5 cols): Risk Distribution Donut Chart */}
        <Card className="flex flex-col lg:col-span-5">
          <div className="border-b border-slate-200 pb-4 dark:border-slate-800">
            <h2 className="text-lg font-bold">Risk Distribution</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Breakdown across Low, Medium, High, and Critical severity classes
            </p>
          </div>

          <div className="mt-4 flex flex-1 flex-col items-center justify-center">
            <div className="relative size-[250px] w-full">
              <ResponsiveContainer height="100%" width="100%">
                <PieChart>
                  <Pie
                    animationBegin={200}
                    animationDuration={800}
                    animationEasing="ease-out"
                    data={riskDistributionData}
                    dataKey="value"
                    innerRadius={70}
                    isAnimationActive={true}
                    nameKey="name"
                    outerRadius={100}
                    paddingAngle={4}
                  >
                    {riskDistributionData.map((entry, index) => (
                      <Cell fill={entry.color} key={`cell-${index}`} />
                    ))}
                  </Pie>
                  <Tooltip
                    content={({ active, payload }) => {
                      if (active && payload && payload.length) {
                        const item = payload[0].payload
                        return (
                          <div className="rounded-lg border border-slate-200 bg-white p-2.5 shadow-md text-xs dark:border-slate-800 dark:bg-slate-900">
                            <span className="font-bold" style={{ color: item.color }}>
                              {item.name} Risk
                            </span>
                            <div className="mt-1 flex items-center justify-between gap-4 text-slate-600 dark:text-slate-300">
                              <span>Total Count:</span>
                              <span className="font-bold">{item.value}</span>
                            </div>
                            <div className="flex items-center justify-between gap-4 text-slate-500">
                              <span>Proportion:</span>
                              <span>{item.percent}%</span>
                            </div>
                          </div>
                        )
                      }
                      return null
                    }}
                  />
                  <Legend
                    formatter={(val) => <span className="text-xs font-semibold">{val}</span>}
                    verticalAlign="bottom"
                  />
                </PieChart>
              </ResponsiveContainer>

              {/* Center Donut Label */}
              <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center pb-8">
                <span className="text-2xl font-black">{threats.length}</span>
                <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                  Inspected
                </span>
              </div>
            </div>

            {/* Quick Summary Pill Bar */}
            <div className="mt-4 grid w-full grid-cols-4 gap-2 border-t border-slate-100 pt-4 text-center text-xs dark:border-slate-800">
              {riskDistributionData.map((item) => (
                <div className="rounded-lg border border-slate-100 p-2 dark:border-slate-800" key={item.name}>
                  <div className="size-2 rounded-full mx-auto mb-1" style={{ backgroundColor: item.color }} />
                  <span className="font-bold">{item.value}</span>
                  <span className="block text-[10px] text-slate-400">{item.name}</span>
                </div>
              ))}
            </div>
          </div>
        </Card>
      </div>

      <Card className="w-full">
        <div className="flex flex-col gap-4 border-b border-slate-200 pb-4 dark:border-slate-800 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-lg font-bold">Threat Density Heatmap</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Density by topic category or geographic region, with click-to-filter threat review
            </p>
          </div>

          <div className="flex items-center gap-2">
            <div className="flex items-center rounded-lg border border-slate-200 bg-slate-50 p-1 dark:border-slate-800 dark:bg-slate-950">
              {['topic', 'region'].map((mode) => (
                <button
                  className={classNames(
                    'rounded px-2.5 py-1 text-xs font-semibold capitalize transition',
                    heatmapMode === mode
                      ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-800 dark:text-slate-100'
                      : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200',
                  )}
                  key={mode}
                  onClick={() => {
                    setHeatmapMode(mode)
                    setHeatmapFilter('')
                  }}
                  type="button"
                >
                  By {mode === 'topic' ? 'Topic' : 'Region'}
                </button>
              ))}
            </div>
            {heatmapFilter && (
              <button
                className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-semibold text-slate-600 hover:text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:text-slate-100"
                onClick={() => setHeatmapFilter('')}
                type="button"
              >
                Clear filter
              </button>
            )}
          </div>
        </div>

        {heatmapError && (
          <div className="mt-3 rounded-lg border border-warning-200 bg-warning-50 p-2 text-xs text-warning-800 dark:border-warning-800 dark:bg-warning-950/50 dark:text-warning-200">
            {heatmapError}
          </div>
        )}

        <div className="mt-6 h-[280px] w-full">
          <ResponsiveContainer height="100%" width="100%">
            <ScatterChart margin={{ top: 20, right: 10, left: -10, bottom: 26 }}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
              <XAxis
                allowDuplicatedCategory={false}
                dataKey="x"
                domain={[0, Math.max(0, heatmapMatrix.xValues.length - 1)]}
                name="dimension"
                tickFormatter={(value) => heatmapMatrix.xValues[value] || ''}
                tick={{ fontSize: 10 }}
                type="number"
              />
              <YAxis
                allowDuplicatedCategory={false}
                dataKey="y"
                domain={[0, Math.max(0, heatmapMatrix.yValues.length - 1)]}
                name="group"
                tickFormatter={(value) => heatmapMatrix.yValues[value] || ''}
                tick={{ fontSize: 10 }}
                type="number"
              />
              <Tooltip
                cursor={{ strokeDasharray: '4 4', stroke: '#94a3b8' }}
                content={({ active, payload }) => {
                  if (!active || !payload || !payload.length) return null
                  const cell = payload[0].payload
                  return (
                    <div className="rounded-lg border border-slate-200 bg-white p-2.5 text-xs shadow-md dark:border-slate-800 dark:bg-slate-900">
                      <div className="font-bold text-slate-900 dark:text-slate-100">{cell.rowLabel}</div>
                      <div className="mt-1 text-slate-600 dark:text-slate-300">{cell.columnLabel}</div>
                      <div className="mt-1 font-bold text-primary-600 dark:text-primary-400">{cell.value} threat density</div>
                    </div>
                  )
                }}
              />
              <Scatter
                data={heatmapMatrix.points}
                fill="#6366f1"
                onClick={(payload) => handleHeatmapClick(payload?.payload || payload)}
                shape={(props) => {
                  const { cx, cy, payload } = props
                  if (!payload) return null
                  const size = 26
                  return (
                    <rect
                      className="cursor-pointer transition-all duration-200"
                      fill={getHeatColor(payload.value, heatmapMatrix.maxValue)}
                      height={size}
                      onClick={() => handleHeatmapClick(payload)}
                      rx={7}
                      stroke={heatmapFilter === payload.columnLabel || heatmapFilter === payload.rowLabel ? '#0f172a' : 'rgba(148,163,184,0.65)'}
                      strokeWidth={heatmapFilter === payload.columnLabel || heatmapFilter === payload.rowLabel ? 1.5 : 1}
                      width={size * 1.4}
                      x={cx - size * 0.7}
                      y={cy - size / 2}
                    />
                  )
                }}
              />
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      </Card>

      {/* BOTTOM ROW: Full-Width Temporal Trend Chart */}
      <Card className="w-full">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-slate-200 pb-4 dark:border-slate-800">
          <div>
            <h2 className="text-lg font-bold">Temporal Threat Trends</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Aggregated threat volume over time with severity and source correlation
            </p>
          </div>

          <div className="flex flex-col gap-3">
            <div className="flex flex-wrap items-center gap-3">
              {/* View Mode Switcher */}
              <div className="flex items-center rounded-lg border border-slate-200 bg-slate-50 p-1 dark:border-slate-800 dark:bg-slate-950">
                <button
                  className={classNames(
                    'rounded px-2.5 py-1 text-xs font-semibold transition',
                    trendView === 'total'
                      ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-800 dark:text-slate-100'
                      : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200',
                  )}
                  onClick={() => setTrendView('total')}
                  type="button"
                >
                  Total
                </button>
                <button
                  className={classNames(
                    'rounded px-2.5 py-1 text-xs font-semibold transition',
                    trendView === 'severity'
                      ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-800 dark:text-slate-100'
                      : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200',
                  )}
                  onClick={() => setTrendView('severity')}
                  type="button"
                >
                  By Severity
                </button>
                <button
                  className={classNames(
                    'rounded px-2.5 py-1 text-xs font-semibold transition',
                    trendView === 'source'
                      ? 'bg-white text-slate-900 shadow-sm dark:bg-slate-800 dark:text-slate-100'
                      : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200',
                  )}
                  onClick={() => setTrendView('source')}
                  type="button"
                >
                  By Source
                </button>
              </div>

              {/* Granularity Switcher */}
              <div className="flex items-center rounded-lg border border-slate-200 bg-slate-50 p-1 dark:border-slate-800 dark:bg-slate-950">
                {['hourly', 'daily', 'weekly'].map((g) => (
                  <button
                    className={classNames(
                      'rounded px-2.5 py-1 text-xs font-semibold capitalize transition',
                      granularity === g
                        ? 'bg-primary-600 text-white shadow-sm'
                        : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200',
                    )}
                    key={g}
                    onClick={() => setGranularity(g)}
                    type="button"
                  >
                    {g}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2 text-xs">
              <label className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950">
                <span className="font-medium text-slate-600 dark:text-slate-300">Start</span>
                <input
                  className="bg-transparent text-slate-800 outline-none dark:text-slate-100"
                  max={trendRange.end}
                  onChange={(event) => setTrendRange((prev) => ({ ...prev, start: event.target.value || prev.start }))}
                  type="date"
                  value={trendRange.start}
                />
              </label>
              <label className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 dark:border-slate-700 dark:bg-slate-950">
                <span className="font-medium text-slate-600 dark:text-slate-300">End</span>
                <input
                  className="bg-transparent text-slate-800 outline-none dark:text-slate-100"
                  min={trendRange.start}
                  onChange={(event) => setTrendRange((prev) => ({ ...prev, end: event.target.value || prev.end }))}
                  type="date"
                  value={trendRange.end}
                />
              </label>
            </div>
          </div>
        </div>

        {/* Chart Area */}
        <div className="mt-6 h-[300px] w-full">
          <ResponsiveContainer height="100%" width="100%">
            <AreaChart data={temporalTrendData} margin={{ bottom: 0, left: -20, right: 10, top: 10 }}>
              <defs>
                <linearGradient id="gradientTotal" x1="0" x2="0" y1="0" y2="1">
                  <stop offset="5%" stopColor="#6366f1" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#6366f1" stopOpacity={0.0} />
                </linearGradient>
                <linearGradient id="gradientCritical" x1="0" x2="0" y1="0" y2="1">
                  <stop offset="5%" stopColor="#ef4444" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#ef4444" stopOpacity={0.0} />
                </linearGradient>
                <linearGradient id="gradientHigh" x1="0" x2="0" y1="0" y2="1">
                  <stop offset="5%" stopColor="#f97316" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#f97316" stopOpacity={0.0} />
                </linearGradient>
                <linearGradient id="gradientTelegram" x1="0" x2="0" y1="0" y2="1">
                  <stop offset="5%" stopColor="#0ea5e9" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#0ea5e9" stopOpacity={0.0} />
                </linearGradient>
                <linearGradient id="gradientTwitter" x1="0" x2="0" y1="0" y2="1">
                  <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0.0} />
                </linearGradient>
              </defs>

              <CartesianGrid opacity={0.15} strokeDasharray="3 3" />
              <XAxis dataKey="time" stroke="#94a3b8" tick={{ fontSize: 11 }} />
              <YAxis stroke="#94a3b8" tick={{ fontSize: 11 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: 'rgba(15, 23, 42, 0.95)',
                  borderColor: '#334155',
                  borderRadius: '0.5rem',
                  color: '#f8fafc',
                  fontSize: '12px',
                }}
              />
              <Legend formatter={(val) => <span className="text-xs font-semibold capitalize">{val}</span>} />

              {trendView === 'total' && (
                <Area
                  dataKey="total"
                  fill="url(#gradientTotal)"
                  name="Total Threats"
                  stroke="#6366f1"
                  strokeWidth={2.5}
                  type="monotone"
                />
              )}

              {trendView === 'severity' && (
                <>
                  <Area
                    dataKey="critical"
                    fill="url(#gradientCritical)"
                    name="Critical"
                    stroke="#ef4444"
                    strokeWidth={2}
                    type="monotone"
                  />
                  <Area
                    dataKey="high"
                    fill="url(#gradientHigh)"
                    name="High"
                    stroke="#f97316"
                    strokeWidth={2}
                    type="monotone"
                  />
                  <Area
                    dataKey="total"
                    fill="url(#gradientTotal)"
                    name="Total"
                    stroke="#6366f1"
                    strokeWidth={1.5}
                    type="monotone"
                  />
                </>
              )}

              {trendView === 'source' && (
                <>
                  <Area
                    dataKey="telegram"
                    fill="url(#gradientTelegram)"
                    name="Telegram"
                    stroke="#0ea5e9"
                    strokeWidth={2}
                    type="monotone"
                  />
                  <Area
                    dataKey="twitter"
                    fill="url(#gradientTwitter)"
                    name="Twitter / X"
                    stroke="#8b5cf6"
                    strokeWidth={2}
                    type="monotone"
                  />
                  <Area
                    dataKey="total"
                    fill="url(#gradientTotal)"
                    name="Total"
                    stroke="#6366f1"
                    strokeWidth={1.5}
                    type="monotone"
                  />
                </>
              )}
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </Card>

      <Card className="w-full">
        <div className="flex flex-col gap-3 border-b border-slate-200 pb-4 sm:flex-row sm:items-center sm:justify-between dark:border-slate-800">
          <div className="flex items-center gap-2">
            <div className="grid size-8 place-items-center rounded-lg bg-danger-50 text-danger-600 dark:bg-danger-950 dark:text-danger-300">
              <Bell size={16} />
            </div>
            <div>
              <h2 className="text-lg font-bold">Recent Alerts</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">Top 5 critical incidents requiring review</p>
            </div>
          </div>

          <Link
            className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary-600 transition hover:text-primary-700 dark:text-primary-400 dark:hover:text-primary-300"
            to="/monitor"
          >
            View All Alerts
            <ArrowRight size={15} />
          </Link>
        </div>

        <div className="mt-5 space-y-3">
          {recentCriticalAlerts.length === 0 ? (
            <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 p-5 text-center text-sm text-slate-500 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-400">
              No critical alerts require acknowledgment.
            </div>
          ) : (
            recentCriticalAlerts.map((alert) => {
              const risk = getRiskCategory(alert.risk_score)
              const source = getSourceMeta(alert.source)
              const SourceIcon = source.icon

              return (
                <div
                  className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950/60 sm:flex-row sm:items-center sm:justify-between"
                  key={alert.id}
                >
                  <div className="flex flex-1 items-start gap-3 min-w-0">
                    <span
                      className={classNames(
                        'inline-grid size-9 shrink-0 place-items-center rounded-lg border',
                        source.badgeColor,
                      )}
                    >
                      <SourceIcon size={16} />
                    </span>

                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge variant={risk.variant}>{risk.category}</Badge>
                        <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
                          {alert.id}
                        </span>
                      </div>
                      <p className="mt-2 text-sm leading-6 text-slate-700 dark:text-slate-300 line-clamp-2">
                        {alert.content}
                      </p>
                      <div className="mt-2 flex items-center gap-2 text-[11px] text-slate-500 dark:text-slate-400">
                        <Clock size={12} />
                        {formatRelativeTime(alert.created_at)}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 sm:self-center">
                    <Button
                      className="text-xs px-2.5 py-1.5"
                      onClick={() => handleAcknowledgeAlert(alert.id)}
                      variant="secondary"
                    >
                      Acknowledge
                    </Button>
                    <Button
                      className="text-xs px-2.5 py-1.5"
                      onClick={() => setSelectedThreatModal(alert)}
                      variant="ghost"
                    >
                      View Details
                    </Button>
                  </div>
                </div>
              )
            })
          )}
        </div>
      </Card>

      {/* Threat Investigation Detail Modal */}
      <ThreatDetailModal
        isOpen={Boolean(selectedThreatModal)}
        onClose={() => setSelectedThreatModal(null)}
        onEscalate={handleEscalateThreat}
        threat={selectedThreatModal}
      />
    </div>
  )
}

export default DashboardPage
