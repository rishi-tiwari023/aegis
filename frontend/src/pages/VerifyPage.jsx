import { useMemo, useRef, useState } from 'react'
import html2canvas from 'html2canvas'
import jsPDF from 'jspdf'
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  Clipboard,
  Download,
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
  let rawSources = getResultValue(result, ['sources', 'evidence', 'citations', 'raw_sources']) || []

  if (!Array.isArray(rawSources)) {
    return []
  }

  // If result provides separate evidence and source arrays, correlate them
  const evidenceList = Array.isArray(result?.evidence) ? result.evidence : []
  const sourcesList = Array.isArray(result?.sources) ? result.sources : []

  if (sourcesList.length > 0 && evidenceList.length > 0 && rawSources === sourcesList) {
    rawSources = sourcesList.map((src) => {
      const matchedEv = evidenceList.find((ev) => ev.source_id === src.id || ev.id === src.id)
      return {
        ...src,
        snippet: src.snippet || matchedEv?.text || matchedEv?.snippet || src.text,
        text: src.text || matchedEv?.text,
      }
    })
  }

  return rawSources.map((source, index) => {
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

function getFactShieldReport(result, sources) {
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
}

function countDetectedClaims(value) {
  return value
    .split(/(?:\n+|(?<=[.!?])\s+)/)
    .map((item) => item.trim())
    .filter((item) => item.length > 18).length
}

function FactShieldReport({ result, sources }) {
  const report = useMemo(() => getFactShieldReport(result, sources), [result, sources])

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
      {report.verdict === 'UNVERIFIED' && (
        <div className="mt-5 rounded-lg border border-slate-200 bg-slate-50 p-4 text-sm leading-6 text-slate-700 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300">
          Insufficient evidence was found to support a confident verdict. Add more context,
          narrow the claim, or retry when additional trusted sources are available.
        </div>
      )}
    </Card>
  )
}

function EvidenceList({ highlightedId, sources }) {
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
          const isTargeted = highlightedId === `evidence-${index + 1}`
          const isExpanded = expandedId === source.id || isTargeted

          return (
            <article
              className={classNames(
                'rounded-lg border border-slate-200 p-4 transition-all duration-300 dark:border-slate-800',
                isTargeted && 'ring-2 ring-primary-500 ring-offset-2 shadow-md dark:ring-offset-slate-900',
              )}
              id={`evidence-${index + 1}`}
              key={source.id}
            >
              <button
                className="flex w-full flex-col gap-3 text-left sm:flex-row sm:items-start sm:justify-between"
                onClick={() => setExpandedId(expandedId === source.id ? '' : source.id)}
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

function CounterNarrativePanel({
  initialCounterNarrative,
  onCitationClick,
  onGenerate,
  onUpdate,
  result,
  sources,
}) {
  const [copied, setCopied] = useState(false)
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [taskStatus, setTaskStatus] = useState('')
  const [text, setText] = useState(initialCounterNarrative)
  const [tone, setTone] = useState('Neutral')

  async function handleGenerate(nextTone = tone) {
    setError('')
    setIsLoading(true)
    setTaskStatus('PENDING')

    try {
      const data = await onGenerate(nextTone, {
        onProgress: (task) => {
          setTaskStatus(task?.status || 'PROCESSING')
        },
      })
      const generatedText = normalizeCounterNarrative(data)
      setText(generatedText)
      onUpdate(generatedText)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setIsLoading(false)
      setTaskStatus('')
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

      {isLoading && (
        <Spinner
          label={
            taskStatus === 'PROCESSING'
              ? `Synthesizing ${tone.toLowerCase()} counter-narrative...`
              : `Submitting ${tone.toLowerCase()} generation task...`
          }
        />
      )}
      {error && (
        <p className="rounded-lg border border-danger-100 bg-danger-50 p-3 text-sm text-danger-700 dark:border-danger-700/40 dark:bg-danger-950 dark:text-danger-100">
          {error}
        </p>
      )}
      <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-5 text-sm leading-7 text-slate-700 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300">
        {renderCitations(narrative, sources, onCitationClick)}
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

function ExportReport({ counterNarrative, result, sources }) {
  const report = getFactShieldReport(result, sources)
  const config = verdictConfig[report.verdict]

  return (
    <div className="w-[794px] bg-white p-10 text-slate-950">
      <p className="text-xs font-bold uppercase tracking-[0.2em] text-primary-700">AEGIS Fact-Shield</p>
      <h1 className="mt-2 text-3xl font-bold">Verification Report</h1>
      <div className="mt-6 rounded-lg border border-slate-200 p-5">
        <p className="text-xs font-semibold uppercase text-slate-500">Verdict</p>
        <p className="mt-2 text-2xl font-bold">{config.label}</p>
        <p className="mt-2 text-sm">Confidence: {Math.round(report.confidence)}%</p>
        <p className="mt-2 text-sm">Based on {report.sourcesCount} sources</p>
      </div>
      <div className="mt-6">
        <h2 className="text-lg font-bold">Reasoning</h2>
        <p className="mt-2 text-sm leading-6">{report.reasoning}</p>
      </div>
      {report.verdict === 'UNVERIFIED' && (
        <div className="mt-6 rounded-lg border border-slate-200 bg-slate-50 p-4 text-sm">
          Insufficient evidence was found to support a confident verdict.
        </div>
      )}
      <div className="mt-6">
        <h2 className="text-lg font-bold">Evidence</h2>
        <div className="mt-3 space-y-3">
          {sources.length === 0 && <p className="text-sm">No evidence sources returned.</p>}
          {sources.map((source, index) => (
            <div className="rounded-lg border border-slate-200 p-4" key={source.id}>
              <p className="text-sm font-bold">
                [{index + 1}] {source.name}
              </p>
              {source.url && <p className="mt-1 break-all text-xs text-primary-700">{source.url}</p>}
              <p className="mt-2 text-sm leading-6">{source.snippet}</p>
              <p className="mt-2 text-xs text-slate-500">Relevance: {Math.round(source.score)}%</p>
            </div>
          ))}
        </div>
      </div>
      <div className="mt-6">
        <h2 className="text-lg font-bold">Counter-Narrative</h2>
        <p className="mt-2 text-sm leading-6">{counterNarrative || 'No counter-narrative generated.'}</p>
      </div>
    </div>
  )
}

function renderCitations(text, sources, onCitationClick) {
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
      <button
        className="mx-1 inline-flex cursor-pointer items-center rounded-md bg-primary-50 px-1.5 py-0.5 font-semibold text-primary-700 transition hover:bg-primary-100 hover:underline dark:bg-primary-950 dark:text-primary-100"
        key={`${part}-${index}`}
        onClick={() => onCitationClick?.(sourceIndex)}
        type="button"
      >
        {part}
      </button>
    )
  })
}

function VerifyTabs({ claim, context, result }) {
  const [activeTab, setActiveTab] = useState('report')
  const [counterNarrative, setCounterNarrative] = useState(
    normalizeCounterNarrative(getResultValue(result, ['counter_narrative', 'counterNarrative', 'rebuttal'])),
  )
  const [highlightedId, setHighlightedId] = useState(null)
  const [isExporting, setIsExporting] = useState(false)
  const exportRef = useRef(null)
  const sources = useMemo(() => normalizeSources(result), [result])
  const initialCounterNarrative = counterNarrative

  function handleCitationClick(sourceIndex) {
    setActiveTab('report')
    const targetId = `evidence-${sourceIndex + 1}`
    setHighlightedId(targetId)

    setTimeout(() => {
      const el = document.getElementById(targetId)
      if (el) {
        el.scrollIntoView({ behavior: 'smooth', block: 'center' })
      }
    }, 100)

    setTimeout(() => {
      setHighlightedId(null)
    }, 3000)
  }

  const tabs = [
    { id: 'report', label: 'Verification Report' },
    { id: 'counter', label: 'Counter-Narrative' },
    { id: 'raw', label: 'Raw Sources' },
  ]

  async function handleExportPdf() {
    if (!exportRef.current) {
      return
    }

    setIsExporting(true)

    try {
      const canvas = await html2canvas(exportRef.current, {
        backgroundColor: '#ffffff',
        scale: 2,
      })
      const imageData = canvas.toDataURL('image/png')
      const pdf = new jsPDF('p', 'mm', 'a4')
      const pageWidth = pdf.internal.pageSize.getWidth()
      const pageHeight = pdf.internal.pageSize.getHeight()
      const imageWidth = pageWidth
      const imageHeight = (canvas.height * imageWidth) / canvas.width
      let heightLeft = imageHeight
      let position = 0

      pdf.addImage(imageData, 'PNG', 0, position, imageWidth, imageHeight)
      heightLeft -= pageHeight

      while (heightLeft > 0) {
        position = heightLeft - imageHeight
        pdf.addPage()
        pdf.addImage(imageData, 'PNG', 0, position, imageWidth, imageHeight)
        heightLeft -= pageHeight
      }

      pdf.save('aegis-fact-shield-report.pdf')
    } finally {
      setIsExporting(false)
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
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
        <Button disabled={isExporting} loading={isExporting} onClick={handleExportPdf} variant="secondary">
          <Download size={17} />
          Export as PDF
        </Button>
      </div>

      {activeTab === 'report' && (
        <>
          <FactShieldReport result={result} sources={sources} />
          <EvidenceList highlightedId={highlightedId} sources={sources} />
        </>
      )}
      {activeTab === 'counter' && (
        <CounterNarrativePanel
          initialCounterNarrative={initialCounterNarrative}
          key={`${claim}-${initialCounterNarrative}`}
          onCitationClick={handleCitationClick}
          onGenerate={(tone, options) => generateCounterNarrative(claim, tone, context, options)}
          onUpdate={setCounterNarrative}
          result={result}
          sources={sources}
        />
      )}
      {activeTab === 'raw' && <RawSources sources={sources} />}
      <div className="fixed -left-[9999px] top-0">
        <div ref={exportRef}>
          <ExportReport counterNarrative={counterNarrative} result={result} sources={sources} />
        </div>
      </div>
    </div>
  )
}

function VerifyPage() {
  const [claim, setClaim] = useState('')
  const [context, setContext] = useState('')
  const [isContextOpen, setIsContextOpen] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [taskStatus, setTaskStatus] = useState('')
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  const isClaimTooShort = claim.trim().length > 0 && claim.trim().length < 10
  const canVerify = claim.trim().length >= 10 && !isLoading
  const detectedClaimCount = countDetectedClaims(claim)
  const hasMultipleClaims = detectedClaimCount > 1

  async function runVerification(event) {
    event?.preventDefault()

    if (!canVerify && !isLoading) {
      return
    }

    setError('')
    setResult(null)
    setIsLoading(true)
    setTaskStatus('PENDING')

    try {
      const data = await verifyClaim(claim.trim(), context.trim(), {
        onProgress: (task) => {
          setTaskStatus(task?.status || 'PROCESSING')
        },
      })
      setResult(data)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setIsLoading(false)
      setTaskStatus('')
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
            placeholder="Enter suspicious claim here (minimum 10 characters)..."
            rows={5}
            value={claim}
          />
          {isClaimTooShort && (
            <p className="text-xs font-medium text-warning-700 dark:text-warning-400">
              Claim must be at least 10 characters for verification.
            </p>
          )}
          {hasMultipleClaims && (
            <div className="flex items-start gap-3 rounded-lg border border-warning-100 bg-warning-50 p-4 text-sm text-warning-700 dark:border-warning-700/40 dark:bg-warning-950 dark:text-warning-100">
              <AlertTriangle className="mt-0.5 size-4 shrink-0" />
              <p>
                Multiple claims detected. Verify one claim at a time for the clearest verdict,
                or split the text into separate checks.
              </p>
            </div>
          )}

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
            <Spinner
              label={
                taskStatus === 'PROCESSING'
                  ? 'Verifying claim — analyzing evidence and generating verdict...'
                  : taskStatus === 'PENDING'
                    ? 'Task queued — awaiting verification worker...'
                    : 'Submitting claim for verification...'
              }
            />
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
