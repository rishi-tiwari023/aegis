import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  timeout: 30000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('aegis-token')

  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }

  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      'Unable to complete the request.'

    return Promise.reject(new Error(message))
  },
)

export function analyzeText(text, options = {}) {
  return api.post('/api/v1/analyze', { text, options }).then((response) => response.data)
}

export function verifyClaim(claim, context = '') {
  return api.post('/api/v1/verify', { claim, context }).then((response) => response.data)
}

export function generateCounterNarrative(claim, tone = 'Neutral', context = '') {
  return api
    .post('/api/v1/counter-narrative', { claim, tone, context })
    .then((response) => response.data)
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

export default api
