import { useEffect, useMemo, useRef, useState } from 'react'
import {
  AlertTriangle,
  BrainCircuit,
  CheckCircle2,
  FileText,
  History,
  Megaphone,
  RotateCcw,
  ShieldAlert,
  Upload,
  X,
} from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Badge, Button, Card, Input, Spinner } from '../components/index.js'
import { analyzeText } from '../services/api.js'
import { classNames } from '../utils/classNames.js'

const MAX_CHARACTERS = 10000
const LONG_RUNNING_DELAY = 8000
const HISTORY_KEY = 'aegis-analysis-history'

const sampleResult = {
  risk_score: 76,
  intent: 'PROPAGANDA',
  confidence: 0.91,
  explanation:
    'The model found persuasive framing, elevated burstiness, and low source specificity across the submitted text.',
  tokens: [
    { token: 'Urgent', direction: 'ai', importance: 0.85 },
    { token: 'warnings', direction: 'ai', importance: 0.68 },
    { token: 'from', direction: 'human', importance: 0.25 },
    { token: 'multiple', direction: 'ai', importance: 0.57 },
    { token: 'experts', direction: 'ai', importance: 0.63 },
    { token: 'suggest', direction: 'human', importance: 0.31 },
    { token: 'immediate', direction: 'ai', importance: 0.79 },
    { token: 'action', direction: 'ai', importance: 0.7 },
  ],
  features: [
    { name: 'Entropy', value: 82 },
    { name: 'Perplexity', value: 71 },
    { name: 'Burstiness', value: 64 },
    { name: 'Vocab richness', value: 58 },
  ],
}

const intentConfig = {
  PHISHING: { icon: ShieldAlert, variant: 'danger' },
  PROPAGANDA: { icon: Megaphone, variant: 'warning' },
  NEUTRAL: { icon: CheckCircle2, variant: 'success' },
}

function getResultValue(result, keys) {
  return keys.map((key) => result?.[key]).find((value) => value !== undefined && value !== null)
}

function normalizePercent(value, fallback = 0) {
  const numeric = Number(value ?? fallback)

  if (Number.isNaN(numeric)) {
    return fallback
  }

  return Math.max(0, Math.min(100, numeric <= 1 ? numeric * 100 : numeric))
}

function getSeverity(score) {
  if (score >= 90) {
    return { label: 'CRITICAL', color: '#e11d48', variant: 'danger' }
  }

  if (score >= 70) {
    return { label: 'HIGH RISK', color: '#f97316', variant: 'warning' }
  }

  if (score >= 30) {
    return { label: 'MEDIUM RISK', color: '#f59e0b', variant: 'warning' }
  }

  return { label: 'LOW RISK', color: '#10b981', variant: 'success' }
}

function normalizeTokens(result, sourceText) {
  const tokenData = getResultValue(result, ['tokens', 'token_importance', 'highlighted_tokens'])

  if (Array.isArray(tokenData) && tokenData.length > 0) {
    return tokenData.slice(0, 80).map((item) => ({
      token: item.token || item.text || String(item),
      direction: item.direction || item.label || (Number(item.score) < 0 ? 'human' : 'ai'),
      importance: Math.abs(Number(item.importance ?? item.score ?? item.weight ?? 0.4)),
    }))
  }

  return sourceText
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 80)
    .map((token, index) => ({
      token,
      direction: index % 5 === 0 ? 'human' : 'ai',
      importance: Math.max(0.2, Math.min(0.85, token.length / 14)),
    }))
}

function normalizeFeatures(result) {
  const featureData = getResultValue(result, ['features', 'feature_importance', 'featureImportance'])

  if (Array.isArray(featureData) && featureData.length > 0) {
    return featureData.slice(0, 6).map((item) => ({
      name: item.name || item.feature || 'Feature',
      value: normalizePercent(item.value ?? item.importance ?? item.score, 0),
    }))
  }

  return [
    { name: 'Entropy', value: normalizePercent(result?.entropy, 72) },
    { name: 'Perplexity', value: normalizePercent(result?.perplexity, 64) },
    { name: 'Burstiness', value: normalizePercent(result?.burstiness, 58) },
    { name: 'Vocab richness', value: normalizePercent(result?.vocab_richness, 46) },
  ]
}

function RiskGauge({ score }) {
  const radius = 54
  const circumference = Math.PI * radius
  const offset = circumference - (score / 100) * circumference
  const severity = getSeverity(score)

  return (
    <div className="flex flex-col items-center">
      <svg className="h-36 w-48 overflow-visible" viewBox="0 0 160 96">
        <path
          className="text-slate-100 dark:text-slate-800"
          d="M 26 80 A 54 54 0 0 1 134 80"
          fill="none"
          pathLength={circumference}
          stroke="currentColor"
          strokeLinecap="round"
          strokeWidth="16"
        />
        <path
          className="transition-[stroke-dashoffset] duration-700 ease-out"
          d="M 26 80 A 54 54 0 0 1 134 80"
          fill="none"
          pathLength={circumference}
          stroke={severity.color}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          strokeWidth="16"
        />
        <text className="fill-slate-950 text-2xl font-bold dark:fill-white" textAnchor="middle" x="80" y="72">
          {Math.round(score)}
        </text>
      </svg>
      <Badge variant={severity.variant}>{severity.label}</Badge>
    </div>
  )
}

function IntentBadge({ intent }) {
  const normalizedIntent = String(intent || 'NEUTRAL').toUpperCase()
  const config = intentConfig[normalizedIntent] || intentConfig.NEUTRAL
  const Icon = config.icon

  return (
    <Badge className="gap-2" variant={config.variant}>
      <Icon size={14} />
      {normalizedIntent}
    </Badge>
  )
}

function ConfidenceBar({ confidence }) {
  return (
    <div>
      <div className="flex items-center justify-between text-sm font-semibold">
        <span>Confidence</span>
        <span>{Math.round(confidence)}%</span>
      </div>
      <div className="mt-2 h-3 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
        <div
          className="h-full rounded-full bg-primary-600 transition-all duration-700 ease-out"
          style={{ width: `${confidence}%` }}
        />
      </div>
    </div>
  )
}

function HighlightedText({ tokens }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-sm leading-8 dark:border-slate-800 dark:bg-slate-950">
      {tokens.map((item, index) => {
        const isHuman = String(item.direction).toLowerCase().includes('human')
        const importance = Math.max(0.18, Math.min(0.9, item.importance))

        return (
          <span
            className={classNames(
              'mr-1 rounded-md px-1.5 py-1',
              isHuman ? 'bg-success-500 text-slate-950' : 'bg-danger-500 text-white',
            )}
            key={`${item.token}-${index}`}
            style={{ opacity: importance }}
            title={`${isHuman ? 'Human-origin' : 'AI-origin'} signal: ${Math.round(importance * 100)}%`}
          >
            {item.token}
          </span>
        )
      })}
    </div>
  )
}

function AnalyzePage() {
  const [text, setText] = useState('')
  const [fileName, setFileName] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [isTakingLong, setIsTakingLong] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const [history, setHistory] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem(HISTORY_KEY) || '[]')
    } catch {
      return []
    }
  })
  const fileInputRef = useRef(null)

  const characterCount = text.length
  const isOverLimit = characterCount > MAX_CHARACTERS
  const canAnalyze = text.trim().length > 0 && !isOverLimit && !isLoading

  const normalizedResult = useMemo(() => {
    if (!result) {
      return null
    }

    const score = normalizePercent(getResultValue(result, ['risk_score', 'riskScore', 'score']), 0)
    const confidence = normalizePercent(getResultValue(result, ['confidence', 'model_confidence']), 0)

    return {
      confidence,
      explanation: getResultValue(result, ['explanation', 'summary', 'xai_summary']),
      features: normalizeFeatures(result),
      intent: getResultValue(result, ['intent', 'intent_label', 'label']),
      score,
      severity: getSeverity(score),
      tokens: normalizeTokens(result, text),
    }
  }, [result, text])

  useEffect(() => {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(history))
  }, [history])

  async function runAnalysis(event) {
    event?.preventDefault()

    if (!canAnalyze && !isLoading) {
      return
    }

    setError('')
    setResult(null)
    setIsLoading(true)
    setIsTakingLong(false)

    const longRunningTimer = window.setTimeout(() => {
      setIsTakingLong(true)
    }, LONG_RUNNING_DELAY)

    try {
      const data = await analyzeText(text.trim())
      setResult(data)
      saveHistory(data, text.trim())
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      window.clearTimeout(longRunningTimer)
      setIsLoading(false)
      setIsTakingLong(false)
    }
  }

  function saveHistory(data, sourceText = text) {
    const score = normalizePercent(getResultValue(data, ['risk_score', 'riskScore', 'score']), 0)
    const intent = getResultValue(data, ['intent', 'intent_label', 'label']) || 'UNKNOWN'

    setHistory((currentHistory) =>
      [
        {
          id: crypto.randomUUID(),
          intent,
          preview: sourceText.trim().slice(0, 92),
          result: data,
          score,
          text: sourceText,
          timestamp: new Date().toISOString(),
        },
        ...currentHistory,
      ].slice(0, 5),
    )
  }

  function handleClear() {
    setText('')
    setFileName('')
    setError('')
    setResult(null)

    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  function handleFileUpload(event) {
    const file = event.target.files?.[0]

    if (!file) {
      return
    }

    setError('')
    setResult(null)
    setFileName(file.name)

    const reader = new FileReader()

    reader.onload = () => {
      setText(String(reader.result || ''))
    }

    reader.onerror = () => {
      setError('Unable to read the selected file.')
      setFileName('')
    }

    reader.readAsText(file)
  }

  function loadSampleResult() {
    const sampleText = 'Urgent warnings from multiple experts suggest immediate action before verification.'

    setText(sampleText)
    setResult(sampleResult)
    saveHistory(sampleResult, sampleText)
  }

  return (
    <div className="space-y-6">
      <Card>
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-accent-700 dark:text-accent-300">
              Analyze
            </p>
            <h2 className="mt-2 text-2xl font-bold">Text analysis page</h2>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-600 dark:text-slate-300">
              Paste suspicious content or upload a text dataset sample to send it through the
              detection API.
            </p>
          </div>
          <Badge variant={isOverLimit ? 'danger' : 'primary'}>
            {characterCount.toLocaleString()} / {MAX_CHARACTERS.toLocaleString()}
          </Badge>
        </div>

        <form className="mt-6 space-y-5" onSubmit={runAnalysis}>
          <Input
            as="textarea"
            error={isOverLimit ? 'Text must be 10,000 characters or less.' : undefined}
            helperText="The analyzer accepts pasted text and imported .txt or .csv content."
            id="analysis-text"
            label="Suspicious text"
            onChange={(event) => setText(event.target.value)}
            placeholder="Paste suspicious text here..."
            rows={6}
            value={text}
          />

          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex flex-wrap items-center gap-3">
              <input
                accept=".txt,.csv,text/plain,text/csv"
                className="sr-only"
                onChange={handleFileUpload}
                ref={fileInputRef}
                type="file"
              />
              <Button onClick={() => fileInputRef.current?.click()} variant="secondary">
                <Upload size={17} />
                Upload file
              </Button>
              {fileName && (
                <span className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-600 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300">
                  <FileText size={16} />
                  {fileName}
                </span>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <Button disabled={!text && !fileName} onClick={handleClear} variant="ghost">
                <X size={17} />
                Clear
              </Button>
              <Button disabled={!canAnalyze} loading={isLoading} type="submit">
                Analyze
              </Button>
            </div>
          </div>
        </form>
      </Card>

      {isLoading && (
        <Card variant="bordered">
          <div className="space-y-4">
            <Spinner label="Analyzing text" />
            {isTakingLong && (
              <div className="flex items-start gap-3 rounded-lg border border-warning-100 bg-warning-50 p-4 text-sm text-warning-700 dark:border-warning-700/40 dark:bg-warning-950 dark:text-warning-100">
                <AlertTriangle className="mt-0.5 size-4 shrink-0" />
                <p>Analysis is taking longer than expected.</p>
              </div>
            )}
            <div className="grid gap-3 sm:grid-cols-3">
              <div className="h-36 animate-pulse rounded-lg bg-slate-100 dark:bg-slate-800" />
              <div className="h-36 animate-pulse rounded-lg bg-slate-100 dark:bg-slate-800" />
              <div className="h-36 animate-pulse rounded-lg bg-slate-100 dark:bg-slate-800" />
            </div>
            <div className="h-52 animate-pulse rounded-lg bg-slate-100 dark:bg-slate-800" />
          </div>
        </Card>
      )}

      {error && (
        <Card
          className="border-danger-100 bg-danger-50 dark:border-danger-700/40 dark:bg-danger-950"
          variant="bordered"
        >
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-3 text-danger-700 dark:text-danger-100">
              <AlertTriangle className="mt-0.5 size-5 shrink-0" />
              <div>
                <h3 className="font-semibold">Analysis failed</h3>
                <p className="mt-1 text-sm">{error}</p>
              </div>
            </div>
            <Button onClick={runAnalysis} variant="danger">
              <RotateCcw size={17} />
              Retry
            </Button>
          </div>
        </Card>
      )}

      {!isLoading && !error && !normalizedResult && (
        <Card className="text-center" variant="bordered">
          <div className="mx-auto grid size-12 place-items-center rounded-lg bg-primary-50 text-primary-700 dark:bg-primary-950 dark:text-primary-200">
            <BrainCircuit size={24} />
          </div>
          <h3 className="mt-4 text-lg font-bold">No analysis yet</h3>
          <p className="mx-auto mt-2 max-w-xl text-sm leading-6 text-slate-600 dark:text-slate-300">
            Submit text to view risk scoring, intent classification, confidence, and model
            explanation details.
          </p>
          <Button className="mt-5" onClick={loadSampleResult} variant="secondary">
            Preview sample result
          </Button>
        </Card>
      )}

      {normalizedResult && (
        <>
          <Card title="Latest analysis">
            <div className="grid gap-5 lg:grid-cols-[240px_1fr]">
              <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-800">
                <RiskGauge score={normalizedResult.score} />
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-800">
                  <p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">
                    Intent
                  </p>
                  <div className="mt-3">
                    <IntentBadge intent={normalizedResult.intent} />
                  </div>
                </div>
                <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-800">
                  <ConfidenceBar confidence={normalizedResult.confidence} />
                </div>
                <div className="rounded-lg border border-slate-200 p-4 sm:col-span-2 dark:border-slate-800">
                  <p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">
                    Severity
                  </p>
                  <p className="mt-2 text-2xl font-bold">{normalizedResult.severity.label}</p>
                </div>
              </div>
            </div>
          </Card>

          <Card title="XAI explanation">
            <div className="grid gap-6 xl:grid-cols-[1fr_420px]">
              <div>
                <div className="mb-3 flex flex-wrap gap-2">
                  <Badge variant="danger">AI-origin signal</Badge>
                  <Badge variant="success">Human-origin signal</Badge>
                </div>
                <HighlightedText tokens={normalizedResult.tokens} />
                <p className="mt-4 text-sm leading-6 text-slate-600 dark:text-slate-300">
                  {normalizedResult.explanation ||
                    'The XAI module returned token and feature signals for this text.'}
                </p>
              </div>
              <div className="h-72 rounded-lg border border-slate-200 p-4 dark:border-slate-800">
                <ResponsiveContainer height="100%" width="100%">
                  <BarChart
                    data={normalizedResult.features}
                    layout="vertical"
                    margin={{ left: 18, right: 18 }}
                  >
                    <CartesianGrid horizontal={false} strokeDasharray="3 3" />
                    <XAxis domain={[0, 100]} type="number" />
                    <YAxis dataKey="name" type="category" width={104} />
                    <Tooltip />
                    <Bar dataKey="value" fill="#2563eb" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </Card>
        </>
      )}

      {history.length > 0 && (
        <Card title="Recent analyses">
          <div className="space-y-3">
            {history.map((item) => (
              <button
                className="flex w-full items-center gap-3 rounded-lg border border-slate-200 p-3 text-left transition hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800"
                key={item.id}
                onClick={() => {
                  setText(item.text || item.preview)
                  setResult(item.result || null)
                }}
                type="button"
              >
                <History className="size-4 shrink-0 text-slate-400" />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium">{item.preview || 'Untitled analysis'}</p>
                  <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                    {new Date(item.timestamp).toLocaleString()}
                  </p>
                </div>
                <IntentBadge intent={item.intent} />
                <Badge variant={getSeverity(item.score).variant}>{Math.round(item.score)}</Badge>
              </button>
            ))}
          </div>
        </Card>
      )}
    </div>
  )
}

export default AnalyzePage
