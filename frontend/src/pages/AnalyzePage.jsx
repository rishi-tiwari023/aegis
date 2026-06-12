import { useRef, useState } from 'react'
import { AlertTriangle, FileText, RotateCcw, Upload, X } from 'lucide-react'
import { Badge, Button, Card, Input, Spinner } from '../components/index.js'
import { analyzeText } from '../services/api.js'

const MAX_CHARACTERS = 10000
const LONG_RUNNING_DELAY = 8000

function getResultValue(result, keys) {
  return keys.map((key) => result?.[key]).find((value) => value !== undefined && value !== null)
}

function AnalyzePage() {
  const [text, setText] = useState('')
  const [fileName, setFileName] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [isTakingLong, setIsTakingLong] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const fileInputRef = useRef(null)

  const characterCount = text.length
  const isOverLimit = characterCount > MAX_CHARACTERS
  const canAnalyze = text.trim().length > 0 && !isOverLimit && !isLoading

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
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      window.clearTimeout(longRunningTimer)
      setIsLoading(false)
      setIsTakingLong(false)
    }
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

  const riskScore = getResultValue(result, ['risk_score', 'riskScore', 'score'])
  const intent = getResultValue(result, ['intent', 'intent_label', 'label'])
  const explanation = getResultValue(result, ['explanation', 'summary', 'xai_summary'])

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
              <div className="h-20 animate-pulse rounded-lg bg-slate-100 dark:bg-slate-800" />
              <div className="h-20 animate-pulse rounded-lg bg-slate-100 dark:bg-slate-800" />
              <div className="h-20 animate-pulse rounded-lg bg-slate-100 dark:bg-slate-800" />
            </div>
          </div>
        </Card>
      )}

      {error && (
        <Card className="border-danger-100 bg-danger-50 dark:border-danger-700/40 dark:bg-danger-950" variant="bordered">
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

      {result && (
        <Card title="Latest analysis">
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-800">
              <p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">
                Risk score
              </p>
              <p className="mt-2 text-2xl font-bold">{riskScore ?? 'Pending'}</p>
            </div>
            <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-800">
              <p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">
                Intent
              </p>
              <p className="mt-2 text-2xl font-bold">{intent ?? 'Unknown'}</p>
            </div>
            <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-800">
              <p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">
                XAI summary
              </p>
              <p className="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-300">
                {explanation ?? 'Response received from detection API.'}
              </p>
            </div>
          </div>
        </Card>
      )}
    </div>
  )
}

export default AnalyzePage
