import axios from 'axios'
import {
  API_SERVER_ERROR_EVENT,
  AUTH_INVALID_EVENT,
  AUTH_TOKEN_KEY,
} from '../auth/session.js'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  timeout: 30000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(AUTH_TOKEN_KEY)
  const isLoginRequest = config.url?.endsWith('/auth/login')

  if (token && !isLoginRequest) {
    config.headers.Authorization = `Bearer ${token}`
  }

  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status

    if (status === 401 && !error.config?.url?.endsWith('/auth/login')) {
      localStorage.removeItem(AUTH_TOKEN_KEY)
      window.dispatchEvent(new Event(AUTH_INVALID_EVENT))
    }

    if (status === 500) {
      window.dispatchEvent(new Event(API_SERVER_ERROR_EVENT))
    }

    const rawDetail = error.response?.data?.detail
    const detailMessage = Array.isArray(rawDetail)
      ? rawDetail.map((item) => item.msg || item.message || JSON.stringify(item)).join('; ')
      : typeof rawDetail === 'string'
        ? rawDetail
        : null

    const message =
      detailMessage ||
      error.response?.data?.message ||
      error.message ||
      'Unable to complete the request.'

    return Promise.reject(new Error(message))
  },
)

export function analyzeText(text, options = {}) {
  return api.post('/api/v1/analyze', { text, options }).then((response) => response.data)
}

export function loginWithEmail(email, password) {
  const formData = new URLSearchParams({ username: email.trim(), password })

  return api
    .post('/api/v1/auth/login', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })
    .then((response) => response.data)
}

export function getTaskStatus(taskId) {
  return api.get(`/api/v1/tasks/${taskId}`).then((response) => response.data)
}

/**
 * Reusable polling utility for asynchronous backend tasks.
 * Polls /api/v1/tasks/{taskId} until status is COMPLETED or FAILED, or timeout is reached.
 *
 * @param {string} taskId
 * @param {object} [options]
 * @param {number} [options.interval=1000] - Polling interval in ms
 * @param {number} [options.timeout=60000] - Max polling duration in ms
 * @param {function} [options.onProgress] - Callback on status change (receives task object)
 * @returns {Promise<any>} Resolves with task.result or throws on error/timeout
 */
export async function pollTask(taskId, { interval = 1000, timeout = 60000, onProgress } = {}) {
  const startTime = Date.now()

  while (Date.now() - startTime < timeout) {
    const task = await getTaskStatus(taskId)

    if (onProgress && typeof onProgress === 'function') {
      onProgress(task)
    }

    if (task.status === 'COMPLETED') {
      return task.result
    }

    if (task.status === 'FAILED') {
      throw new Error(task.error || 'Task failed during execution.')
    }

    await new Promise((resolve) => setTimeout(resolve, interval))
  }

  throw new Error(`Task ${taskId} timed out after ${timeout / 1000} seconds.`)
}

export async function verifyClaim(claim, context = '', { onProgress } = {}) {
  const payload = {
    claim,
    ...(context ? { context } : {}),
  }
  const response = await api.post('/api/v1/verify', payload)
  const data = response.data

  // Handle immediate completion if returned directly
  if (data?.status === 'COMPLETED' && data.result) {
    return data.result
  }

  // Handle async task polling
  if (data?.task_id) {
    if (onProgress && typeof onProgress === 'function') {
      onProgress(data)
    }
    return await pollTask(data.task_id, { onProgress })
  }

  return data
}

const TONE_MAP = {
  formal: 'formal',
  Formal: 'formal',
  neutral: 'neutral',
  Neutral: 'neutral',
  persuasive: 'persuasive',
  Persuasive: 'persuasive',
}

export async function generateCounterNarrative(
  flaggedText,
  tone = 'neutral',
  context = '',
  { onProgress } = {},
) {
  const normalizedTone = TONE_MAP[tone] || 'neutral'
  const payload = {
    flagged_text: flaggedText,
    tone: normalizedTone,
    ...(context ? { context } : {}),
  }
  const response = await api.post('/api/v1/counter-narrative', payload)
  const data = response.data

  if (data?.status === 'COMPLETED' && data.result) {
    return data.result
  }

  if (data?.task_id) {
    if (onProgress && typeof onProgress === 'function') {
      onProgress(data)
    }
    return await pollTask(data.task_id, { onProgress })
  }

  return data
}

export function getAgentStatus() {
  return api.get('/api/v1/agents/status').then((response) => response.data)
}

export function controlAgent(agentId, action) {
  return api
    .post(`/api/v1/agents/${action}`, { agent_id: agentId })
    .then((response) => response.data)
}

export function getHealth() {
  return api.get('/api/v1/health').then((response) => response.data)
}

export function getDashboardStats() {
  return api.get('/api/v1/dashboard/stats').then((response) => response.data)
}

export function getDashboardThreats(limit = 100) {
  return api.get('/api/v1/dashboard/threats', { params: { limit } }).then((response) => response.data)
}

export function getDashboardTrends(granularity = 'hourly') {
  return api
    .get('/api/v1/dashboard/trends', { params: { granularity } })
    .then((response) => response.data)
}

export function getDashboardHeatmap() {
  return api.get('/api/v1/dashboard/heatmap').then((response) => response.data)
}

export default api
