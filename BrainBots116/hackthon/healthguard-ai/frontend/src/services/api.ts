import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
})

export const healthApi = {
  getDashboard:  () => api.get('/dashboard'),
  getHealthData: (limit = 30) => api.get(`/health-data?limit=${limit}`),
  postHealthData:(data: object) => api.post('/health-data', data),
  getTrends:     (days = 7) => api.get(`/trends?days=${days}`),
  getBaseline:   () => api.get('/baseline'),
  getRisk:       () => api.get('/risk'),
  getAlerts:     (resolved = false) => api.get(`/alerts?resolved=${resolved}`),
  agentAnalyze:  (data = {}) => api.post('/agent/analyze', data),
  agentChat:     (message: string, history: object[] = []) =>
    api.post('/agent/chat', { message, conversation_history: history }),
  ragSearch:     (query: string, topK = 3) => api.post('/rag/search', { query, top_k: topK }),
  n8nTrigger:    (data: object) => api.post('/n8n/trigger', data),
  n8nStatus:     () => api.get('/n8n/status'),
  aiStatus:      () => api.get('/ai-status'),
}

export default api
