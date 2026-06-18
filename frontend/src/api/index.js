import axios from 'axios'
import { useUserStore } from '../stores/user'
import router from '../router'

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
})

// 请求拦截器：添加 token
api.interceptors.request.use((config) => {
  const userStore = useUserStore()
  if (userStore.token) {
    // 检查 token 是否过期（基于 JWT payload 中的 exp）
    try {
      const payload = JSON.parse(atob(userStore.token.split('.')[1]))
      if (payload.exp && payload.exp * 1000 < Date.now()) {
        userStore.logout()
        router.push('/admin/login')
        return Promise.reject(new Error('Token 已过期'))
      }
    } catch {
      // token 格式异常，不阻塞请求
    }
    config.headers.Authorization = `Bearer ${userStore.token}`
  }
  return config
})

// 响应拦截器：处理 401
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      // 避免在登录页重复重定向
      if (router.currentRoute.value.path !== '/admin/login') {
        const userStore = useUserStore()
        userStore.logout()
        router.push('/admin/login')
      }
    }
    return Promise.reject(err)
  }
)

// ===== 聊天相关 =====
export const sendMessage = (message, sessionId) =>
  api.post('/chat', { message, session_id: sessionId })

// 流式聊天（SSE）— 支持 metadata 事件（RAG 来源）
export const sendMessageStream = async (message, sessionId, onChunk, onMetadata) => {
  const userStore = useUserStore()
  const headers = { 'Content-Type': 'application/json' }
  if (userStore.token) {
    headers['Authorization'] = `Bearer ${userStore.token}`
  }
  const response = await fetch('/api/chat/stream', {
    method: 'POST',
    headers,
    body: JSON.stringify({ message, session_id: sessionId }),
  })

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`)
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break

    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop() // 保留不完整的行

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const data = line.slice(6).trim()
        if (data === '[DONE]') return
        try {
          const parsed = JSON.parse(data)
          // RAG 来源元数据事件
          if (parsed.type === 'metadata' && parsed.sources && onMetadata) {
            onMetadata(parsed.sources)
          }
          // 内容块事件
          if (parsed.content) {
            onChunk(parsed.content)
          }
        } catch (e) {
          // 忽略解析错误
        }
      }
    }
  }
}

export const clearSession = (sessionId) =>
  api.delete(`/chat/session/${sessionId}`)

// ===== 认证相关 =====
export const login = (username, password) => {
  const formData = new URLSearchParams()
  formData.append('username', username)
  formData.append('password', password)
  return api.post('/auth/login', formData, {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
  })
}

export const getMe = () => api.get('/auth/me')

// ===== 管理后台 =====
export const getDashboard = () => api.get('/admin/dashboard')
export const getKnowledgeList = () => api.get('/admin/knowledge')
export const getKnowledgeDetail = (section) => api.get(`/admin/knowledge/${section}`)
export const updateKnowledge = (section, content) =>
  api.put(`/admin/knowledge/${section}`, { section, content })
export const addKnowledge = (section, content) =>
  api.post('/admin/knowledge', { section, content })
export const deleteKnowledge = (section) =>
  api.delete(`/admin/knowledge/${section}`)
export const getTree = () => api.get('/admin/tree')
export const getChatLogs = () => api.get('/admin/chat-logs')
export const getConfig = () => api.get('/admin/config')
export const updateApiKeyApi = (apiKey) => api.put('/admin/config/api-key', { api_key: apiKey })
export const getPrompt = () => api.get('/admin/prompt')
export const updatePromptApi = (prompt) => api.put('/admin/prompt', { prompt })

// ===== RAG 管理 =====
export const getRagStatus = () => api.get('/admin/rag/status')
export const getRagHealth = () => api.get('/admin/rag/health')
export const triggerReindex = () => api.post('/admin/rag/reindex')
export const triggerReindexSection = (section) => api.post(`/admin/rag/reindex/${section}`)
export const testRagSearch = (query, topK = 3) =>
  api.get('/admin/rag/search-test', { params: { query, top_k: topK } })
export const updateRagSettings = (settings) => api.put('/admin/rag/settings', settings)

export default api
