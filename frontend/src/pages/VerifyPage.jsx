import { useMemo, useState } from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  FileSearch,
  RotateCcw,
  XCircle,
} from 'lucide-react'
import { Badge, Button, Card, Input, Spinner } from '../components/index.js'
import { verifyClaim } from '../services/api.js'
import { classNames } from '../utils/classNames.js'

const verdictConfig = {
  TRUE: {
    icon: CheckCircle2,
    label: 'TRUE',
    variant: 'success',
  },
  FALSE: {
    icon: XCircle,
    label: 'FALSE',
    variant: 'danger',
  },
  PARTIALLY_TRUE: {
    icon: AlertTriangle,
    label: 'PARTIALLY TRUE',
    variant: 'warning',
  },
  UNVERIFIED: {
    icon: CircleHelp,
    label: 'UNVERIFIED',
    variant: 'neutral',
  },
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

function FactShieldReport({ result }) {
  const report = useMemo(() => {
    const verdict = normalizeVerdict(getResultValue(result, ['verdict', 'label', 'status']))
    const confidence = normalizeConfidence(getResultValue(result, ['confidence', 'score']))
    const sources = getResultValue(result, ['sources', 'evidence', 'citations']) || []
    const reasoning =
      getResultValue(result, ['reasoning', 'explanation', 'summary']) ||
      'Fact-Shield completed verification but did not return detailed reasoning.'

    return {
      confidence,
      reasoning,
      sourcesCount: Array.isArray(sources) ? sources.length : Number(sources) || 0,
      verdict,
    }
  }, [result])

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

      {result && <FactShieldReport result={result} />}
    </div>
  )
}

export default VerifyPage
