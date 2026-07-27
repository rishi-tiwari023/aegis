import { useMemo, useState } from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  Clipboard,
  ExternalLink,
  FileSearch,
  RotateCcw,
  XCircle,
} from 'lucide-react'
import { Badge, Button, Card, Input, Spinner } from '../components/index.js'
import { generateCounterNarrative, verifyClaim } from '../services/api.js'
import { classNames } from '../utils/classNames.js'

const toneOptions = ['Formal', 'Neutral', 'Persuasive']

const verdictConfig = {
  TRUE: { icon: CheckCircle2, label: 'TRUE', variant: 'success' },
  FALSE: { icon: XCircle, label: 'FALSE', variant: 'danger' },
  PARTIALLY_TRUE: { icon: AlertTriangle, label: 'PARTIALLY TRUE', variant: 'warning' },
  UNVERIFIED: { icon: CircleHelp, label: 'UNVERIFIED', variant: 'neutral' },
}

function getResultValue(result, keys) {
  return keys.map((key) => result?.[key]).find((value) => value !== undefined && value !== null)
}

function normalizeConfidence(value) {
  const numeric = Number(value ?? 0)

  if (Number.isNaN(numeric)) {
    return 0
  }

  return Math.max(0, Math.min(100, numeric <= 1 ? numeric * 100 : numeric))
}

function normalizeVerdict(value) {
  const normalized = String(value || 'UNVERIFIED').toUpperCase().replace(/[\s-]/g, '_')

  return verdictConfig[normalized] ? normalized : 'UNVERIFIED'
}

function normalizeSources(result) {
  const sources = getResultValue(result, ['sources', 'evidence', 'citations', 'raw_sources']) || []

  if (!Array.isArray(sources)) {
    return []
  }

  return sources.map((source, index) => {
    const score = normalizeConfidence(
      source.relevance_score ?? source.relevance ?? source.score ?? source.confidence,
    )

    return {
      date: source.date || source.published_at || source.timestamp || '',
      fullText:
        source.full_text ||
        source.fullText ||
        source.content ||
        source.text ||
        source.snippet ||
        'No evidence text returned.',
      id: source.id || source.url || `source-${index + 1}`,
      name: source.source_name || source.source || source.name || source.title || `Source ${index + 1}`,
      score,
      snippet: source.snippet || source.summary || source.text || source.content || 'No snippet returned.',
      url: source.url || source.source_url || source.link || '',
      metadata: source,
    }
  })
}

function normalizeCounterNarrative(value) {
  if (!value) {
    return ''
  }

  if (typeof value === 'string') {
    return value
  }

  return value.counter_narrative || value.counterNarrative || value.text || value.response || ''
}

function FactShieldReport({ result, sources }) {
  const report = useMemo(() => {
    const verdict = normalizeVerdict(getResultValue(result, ['verdict', 'label', 'status']))
    const confidence = normalizeConfidence(getResultValue(result, ['confidence', 'score']))
    const reasoning =
      getResultValue(result, ['reasoning', 'explanation', 'summary']) ||
      'Fact-Shield completed verification but did not return detailed reasoning.'

    return {
      confidence,
      reasoning,
      sourcesCount: sources.length,
      verdict,
    }
  }, [result, sources])

  const config = verdictConfig[report.verdict]
  const Icon = config.icon

  return (
    <Card title="Fact-Shield report">
      <div className="grid gap-5 lg:grid-cols-[260px_1fr]">
        <div className="rounded-lg border border-slate-200 p-5 text-center dark:border-slate-800">
          <div
            className={classNames(
              'mx-auto grid size-14 place-items-center rounded-lg',
              config.variant === 'success' &&
                'bg-success-50 text-success-700 dark:bg-success-950 dark:text-success-100',
              config.variant === 'danger' &&
                'bg-danger-50 text-danger-700 dark:bg-danger-950 dark:text-danger-100',
              config.variant === 'warning' &&
                'bg-warning-50 text-warning-700 dark:bg-warning-950 dark:text-warning-100',
              config.variant === 'neutral' &&
                'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200',
            )}
          >
            <Icon size={28} />
          </div>
          <div className="mt-4">
            <Badge className="px-4 py-2 text-sm" variant={config.variant}>
              {config.label}
            </Badge>
          </div>
          <p className="mt-4 text-sm font-medium text-slate-500 dark:text-slate-400">
            Based on {report.sourcesCount} sources
          </p>
        </div>

        <div className="space-y-5 rounded-lg border border-slate-200 p-5 dark:border-slate-800">
          <div>
            <div className="flex items-center justify-between text-sm font-semibold">
              <span>Confidence</span>
              <span>{Math.round(report.confidence)}%</span>
            </div>
            <div className="mt-2 h-3 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
              <div
                className="h-full rounded-full bg-primary-600 transition-all duration-700 ease-out"
                style={{ width: `${report.confidence}%` }}
              />
            </div>
          </div>

          <div>
            <p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">
              Reasoning
            </p>
            <p className="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-300">
              {report.reasoning}
            </p>
          </div>
        </div>
      </div>
    </Card>
  )
}

function EvidenceList({ sources }) {
  const [expandedId, setExpandedId] = useState('')
  const [sortBy, setSortBy] = useState('relevance')

  const sortedSources = useMemo(() => {
    return [...sources].sort((first, second) => {
      if (sortBy === 'source') {
        return first.name.localeCompare(second.name)
      }

      if (sortBy === 'date') {
        return new Date(second.date || 0) - new Date(first.date || 0)
      }

      return second.score - first.score
    })
  }, [sources, sortBy])

  if (sources.length === 0) {
    return (
      <Card className="text-center" variant="bordered">
        <CircleHelp className="mx-auto size-8 text-slate-400" />
        <p className="mt-3 text-sm text-slate-600 dark:text-slate-300">
          No evidence sources were returned for this claim.
        </p>
      </Card>
    )
  }

  return (
    <Card title="Evidence">
      <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <p className="text-sm text-slate-600 dark:text-slate-300">
          {sources.length} source{sources.length === 1 ? '' : 's'} consulted
        </p>
        <select
          className="min-h-10 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium dark:border-slate-700 dark:bg-slate-950"
          onChange={(event) => setSortBy(event.target.value)}
          value={sortBy}
        >
          <option value="relevance">Sort by relevance</option>
          <option value="source">Sort by source name</option>
          <option value="date">Sort by date</option>
        </select>
      </div>

      <div className="space-y-3">
        {sortedSources.map((source, index) => {
          const isExpanded = expandedId === source.id

          return (
            <article
              className="rounded-lg border border-slate-200 p-4 dark:border-slate-800"
              id={`evidence-${index + 1}`}
              key={source.id}
            >
              <button
                className="flex w-full flex-col gap-3 text-left sm:flex-row sm:items-start sm:justify-between"
                onClick={() => setExpandedId(isExpanded ? '' : source.id)}
                type="button"
              >
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="font-semibold">{source.name}</h3>
                    {source.url && (
                      <a
                        className="inline-flex items-center gap-1 text-sm font-medium text-primary-600 hover:text-primary-700"
                        href={source.url}
                        onClick={(event) => event.stopPropagation()}
                        rel="noreferrer"
                        target="_blank"
                      >
                        Open
                        <ExternalLink size={14} />
                      </a>
                    )}
                  </div>
                  <p className="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-300">
                    {source.snippet}
                  </p>
                  {source.date && (
                    <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">{source.date}</p>
                  )}
                </div>
                <Badge variant="primary">{Math.round(source.score)}% relevant</Badge>
              </button>

              {isExpanded && (
                <div className="mt-4 rounded-lg bg-slate-50 p-4 text-sm leading-6 text-slate-700 dark:bg-slate-950 dark:text-slate-300">
                  {source.fullText}
                </div>
              )}
            </article>
          )
        })}
      </div>
    </Card>
  )
}

function CounterNarrativePanel({ initialCounterNarrative, onGenerate, result, sources }) {
  const [copied, setCopied] = useState(false)
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [text, setText] = useState(initialCounterNarrative)
  const [tone, setTone] = useState('Neutral')

  async function handleGenerate(nextTone = tone) {
    setError('')
    setIsLoading(true)

    try {
      const data = await onGenerate(nextTone)
      setText(normalizeCounterNarrative(data))
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setIsLoading(false)
    }
  }

  async function handleCopy() {
    await navigator.clipboard.writeText(narrative)
    setCopied(true)
    window.setTimeout(() => setCopied(false), 1600)
  }

  const narrative =
    text ||
    getResultValue(result, ['counter_narrative', 'counterNarrative', 'rebuttal']) ||
    'Generate a counter-narrative to create an evidence-based response for this claim.'

  return (
    <Card title="Counter-Narrative">
      <div className="mb-4 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-wrap gap-2">
          {toneOptions.map((option) => (
            <Button
              key={option}
              onClick={() => {
                setTone(option)
                handleGenerate(option)
              }}
              variant={tone === option ? 'primary' : 'secondary'}
            >
              {option}
            </Button>
          ))}
        </div>
        <Button disabled={!narrative || isLoading} onClick={handleCopy} variant="secondary">
          <Clipboard size={17} />
          {copied ? 'Copied' : 'Copy'}
        </Button>
      </div>

      {isLoading && <Spinner label={`Generating ${tone.toLowerCase()} response`} />}
      {error && (
        <p className="rounded-lg border border-danger-100 bg-danger-50 p-3 text-sm text-danger-700 dark:border-danger-700/40 dark:bg-danger-950 dark:text-danger-100">
          {error}
        </p>
      )}
      <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-5 text-sm leading-7 text-slate-700 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300">
        {renderCitations(narrative, sources)}
      </div>
      <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
        Tone is generated from the current claim and context.
      </p>
    </Card>
  )
}

function RawSources({ sources }) {
  return (
    <Card title="Raw sources">
      <pre className="max-h-[520px] overflow-auto rounded-lg bg-slate-950 p-4 text-xs leading-6 text-slate-100">
        {JSON.stringify(sources.map((source) => source.metadata), null, 2)}
      </pre>
    </Card>
  )
}

function renderCitations(text, sources) {
  const parts = String(text).split(/(\[\d+\])/g)

  return parts.map((part, index) => {
    const match = part.match(/\[(\d+)\]/)

    if (!match) {
      return <span key={`${part}-${index}`}>{part}</span>
    }

    const sourceIndex = Number(match[1]) - 1
    const source = sources[sourceIndex]

    if (!source) {
      return <span key={`${part}-${index}`}>{part}</span>
    }

    return (
      <a
        className="mx-1 rounded-md bg-primary-50 px-1.5 py-0.5 font-semibold text-primary-700 hover:bg-primary-100 dark:bg-primary-950 dark:text-primary-100"
        href={`#evidence-${sourceIndex + 1}`}
        key={`${part}-${index}`}
      >
        {part}
      </a>
    )
  })
}

function VerifyTabs({ claim, context, result }) {
  const [activeTab, setActiveTab] = useState('report')
  const sources = useMemo(() => normalizeSources(result), [result])
  const initialCounterNarrative = normalizeCounterNarrative(
    getResultValue(result, ['counter_narrative', 'counterNarrative', 'rebuttal']),
  )

  const tabs = [
    { id: 'report', label: 'Verification Report' },
    { id: 'counter', label: 'Counter-Narrative' },
    { id: 'raw', label: 'Raw Sources' },
  ]

  return (
    <div className="space-y-5">
      <div className="flex gap-2 overflow-x-auto rounded-lg border border-slate-200 bg-white p-1 dark:border-slate-800 dark:bg-slate-900">
        {tabs.map((tab) => (
          <button
            className={classNames(
              'whitespace-nowrap rounded-md px-4 py-2 text-sm font-semibold transition',
              activeTab === tab.id
                ? 'bg-primary-600 text-white'
                : 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800',
            )}
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            type="button"
          >
            {tab.label}
          </button>
        ))}
      </div>

      {activeTab === 'report' && (
        <>
          <FactShieldReport result={result} sources={sources} />
          <EvidenceList sources={sources} />
        </>
      )}
      {activeTab === 'counter' && (
        <CounterNarrativePanel
          initialCounterNarrative={initialCounterNarrative}
          key={`${claim}-${initialCounterNarrative}`}
          onGenerate={(tone) => generateCounterNarrative(claim, tone, context)}
          result={result}
          sources={sources}
        />
      )}
      {activeTab === 'raw' && <RawSources sources={sources} />}
    </div>
  )
}

function VerifyPage() {
  const [claim, setClaim] = useState('')
  const [context, setContext] = useState('')
  const [isContextOpen, setIsContextOpen] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  const canVerify = claim.trim().length > 0 && !isLoading

  async function runVerification(event) {
    event?.preventDefault()

    if (!canVerify && !isLoading) {
      return
    }

    setError('')
    setResult(null)
    setIsLoading(true)

    try {
      const data = await verifyClaim(claim.trim(), context.trim())
      setResult(data)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <Card>
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-warning-700 dark:text-warning-500">
              Verify
            </p>
            <h2 className="mt-2 text-2xl font-bold">Fact verification page</h2>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-600 dark:text-slate-300">
              Submit a suspicious claim to generate a Fact-Shield verdict with confidence,
              reasoning, and source coverage.
            </p>
          </div>
          <div className="grid size-12 place-items-center rounded-lg bg-warning-50 text-warning-700 dark:bg-warning-950 dark:text-warning-100">
            <FileSearch size={24} />
          </div>
        </div>

        <form className="mt-6 space-y-5" onSubmit={runVerification}>
          <Input
            as="textarea"
            helperText="Enter one claim at a time for the clearest verification result."
            id="verification-claim"
            label="Suspicious claim"
            onChange={(event) => setClaim(event.target.value)}
            placeholder="Enter suspicious claim here..."
            rows={5}
            value={claim}
          />

          <div className="rounded-lg border border-slate-200 dark:border-slate-800">
            <button
              className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left text-sm font-semibold"
              onClick={() => setIsContextOpen((value) => !value)}
              type="button"
            >
              <span>Add additional context for better verification</span>
              <ChevronDown
                className={classNames('size-4 transition-transform', isContextOpen && 'rotate-180')}
              />
            </button>
            {isContextOpen && (
              <div className="border-t border-slate-200 p-4 dark:border-slate-800">
                <Input
                  as="textarea"
                  helperText="Optional background, source notes, dates, or surrounding text."
                  id="verification-context"
                  label="Additional context"
                  onChange={(event) => setContext(event.target.value)}
                  placeholder="Add additional context for better verification"
                  rows={4}
                  value={context}
                />
              </div>
            )}
          </div>

          <div className="flex justify-end">
            <Button disabled={!canVerify} loading={isLoading} type="submit">
              Verify
            </Button>
          </div>
        </form>
      </Card>

      {isLoading && (
        <Card variant="bordered">
          <div className="space-y-4">
            <Spinner label="Verifying claim" />
            <div className="grid gap-4 lg:grid-cols-[260px_1fr]">
              <div className="h-48 animate-pulse rounded-lg bg-slate-100 dark:bg-slate-800" />
              <div className="h-48 animate-pulse rounded-lg bg-slate-100 dark:bg-slate-800" />
            </div>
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
                <h3 className="font-semibold">Verification failed</h3>
                <p className="mt-1 text-sm">{error}</p>
              </div>
            </div>
            <Button onClick={runVerification} variant="danger">
              <RotateCcw size={17} />
              Retry
            </Button>
          </div>
        </Card>
      )}

      {!isLoading && !error && !result && (
        <Card className="text-center" variant="bordered">
          <div className="mx-auto grid size-12 place-items-center rounded-lg bg-warning-50 text-warning-700 dark:bg-warning-950 dark:text-warning-100">
            <CircleHelp size={24} />
          </div>
          <h3 className="mt-4 text-lg font-bold">No verification report yet</h3>
          <p className="mx-auto mt-2 max-w-xl text-sm leading-6 text-slate-600 dark:text-slate-300">
            Run a claim through Fact-Shield to view verdict, confidence, reasoning, and source count.
          </p>
        </Card>
      )}

      {result && <VerifyTabs claim={claim} context={context} result={result} />}
    </div>
  )
}

export default VerifyPage
