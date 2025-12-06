import axios, { AxiosInstance, AxiosError } from 'axios'
import type {
  User,
  Tenant,
  TenantWithRole,
  AuthResponse,
  RegisterRequest,
  LoginRequest,
  CreateTenantRequest,
  Document,
  DocumentListResponse,
  ChatRequest,
  ChatResponse,
  ConversationResponse,
  ConversationWithMessages,
  UsageStats,
  StreamEvent,
} from './types'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

class ApiClient {
  private client: AxiosInstance

  constructor() {
    this.client = axios.create({
      baseURL: API_URL,
      headers: {
        'Content-Type': 'application/json',
      },
      withCredentials: true, // Important: enables cookie sending/receiving
    })

    // Request interceptor to add tenant header
    this.client.interceptors.request.use(
      (config) => {
        // Add X-Tenant-ID header from localStorage
        if (typeof window !== 'undefined') {
          const tenantId = localStorage.getItem('current_tenant_id')
          if (tenantId && config.headers) {
            config.headers['X-Tenant-ID'] = tenantId
          }
          
          // Debug logging
          console.log('API Request:', {
            method: config.method?.toUpperCase(),
            url: config.url,
            headers: {
              'X-Tenant-ID': tenantId || 'not set',
              'Content-Type': config.headers['Content-Type']
            },
            withCredentials: config.withCredentials
          })
        }
        return config
      },
      (error) => {
        return Promise.reject(error)
      }
    )

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError<{ detail: string }>) => {
        // Handle common errors
        if (error.response?.status === 401) {
          // Handle unauthorized - redirect to login only if not already on login/register
          if (typeof window !== 'undefined' && 
              !window.location.pathname.includes('/login') &&
              !window.location.pathname.includes('/register')) {
            console.error('Unauthorized - clearing auth and redirecting to login')
            // Clear localStorage
            localStorage.removeItem('current_tenant_id')
            localStorage.removeItem('app-storage')
            // Redirect to login
            window.location.href = '/login'
          }
        }
        return Promise.reject(error)
      }
    )
  }

  // Auth endpoints
  async register(data: RegisterRequest): Promise<AuthResponse> {
    const response = await this.client.post('/api/auth/register', data)
    return response.data
  }

  async login(email: string, password: string): Promise<AuthResponse> {
    const response = await this.client.post('/api/auth/login', { email, password })
    return response.data
  }

  async logout(): Promise<void> {
    await this.client.post('/api/auth/logout')
  }

  async getCurrentUser(): Promise<User> {
    const response = await this.client.get('/api/auth/me')
    return response.data
  }

  // Document endpoints
  async getDocuments(skip: number = 0, limit: number = 100): Promise<DocumentListResponse> {
    const response = await this.client.get('/api/documents', {
      params: { skip, limit },
    })
    return response.data
  }

  async getDocument(documentId: string): Promise<Document> {
    const response = await this.client.get(`/api/documents/${documentId}`)
    return response.data
  }

  async uploadDocument(file: File, onProgress?: (progress: number) => void): Promise<Document> {
    const formData = new FormData()
    formData.append('file', file)

    const response = await this.client.post('/api/documents', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total)
          onProgress(progress)
        }
      },
    })
    return response.data
  }

  async deleteDocument(documentId: string): Promise<{ message: string }> {
    const response = await this.client.delete(`/api/documents/${documentId}`)
    return response.data
  }

  async triggerIngestion(documentId: string): Promise<{ message: string; document_id: string; status: string }> {
    const response = await this.client.post(`/api/documents/${documentId}/ingest`)
    return response.data
  }

  // Chat endpoints
  async sendMessage(tenantId: string, message: string, sessionId?: string) {
    const response = await this.client.post('/api/chat', {
      tenant_id: tenantId,
      message,
      session_id: sessionId,
    })
    return response.data
  }

  async getChatSessions(tenantId: string) {
    const response = await this.client.get('/api/chat/sessions', {
      params: { tenant_id: tenantId },
    })
    return response.data
  }

  // RAG Chat endpoints
  async chatWithRAG(request: ChatRequest): Promise<ChatResponse> {
    const response = await this.client.post('/api/chat', request)
    return response.data
  }

  async streamChatWithRAG(request: ChatRequest): Promise<ReadableStream<StreamEvent>> {
    const response = await fetch(`${API_URL}/api/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': this.getAuthHeader(),
      },
      body: JSON.stringify(request),
    })

    if (!response.ok) {
      throw new Error(`Stream failed: ${response.statusText}`)
    }

    return response.body as ReadableStream<StreamEvent>
  }

  async getConversations(skip: number = 0, limit: number = 50): Promise<ConversationResponse[]> {
    const response = await this.client.get('/api/chat/conversations', {
      params: { skip, limit },
    })
    // Handle both wrapped and unwrapped responses
    const data = response.data
    return Array.isArray(data) ? data : (data.conversations || data.items || [])
  }

  async getConversation(conversationId: string): Promise<ConversationWithMessages> {
    const response = await this.client.get(`/api/chat/conversations/${conversationId}`)
    return response.data
  }

  async searchConversations(query: string, limit: number = 20): Promise<ConversationResponse[]> {
    const response = await this.client.get('/api/chat/conversations/search', {
      params: { query, limit },
    })
    // Handle both wrapped and unwrapped responses
    const data = response.data
    return Array.isArray(data) ? data : (data.conversations || data.items || data.results || [])
  }

  async generateConversationTitle(conversationId: string): Promise<ConversationResponse> {
    const response = await this.client.post(`/api/chat/conversations/${conversationId}/generate-title`)
    return response.data
  }

  async deleteConversation(conversationId: string): Promise<{ message: string }> {
    const response = await this.client.delete(`/api/chat/conversations/${conversationId}`)
    return response.data
  }

  async exportConversation(conversationId: string, format: 'markdown' | 'json' | 'text' = 'markdown'): Promise<string> {
    const response = await this.client.get(`/api/chat/conversations/${conversationId}/export`, {
      params: { format },
    })
    return response.data
  }

  async getUsageStats(): Promise<UsageStats> {
    const response = await this.client.get('/api/chat/usage')
    return response.data
  }

  private getAuthHeader(): string {
    if (typeof window !== 'undefined') {
      const token = localStorage.getItem('access_token')
      return `Bearer ${token || ''}`
    }
    return ''
  }

  // Tenant endpoints
  async getTenants(): Promise<TenantWithRole[]> {
    const response = await this.client.get('/api/tenants')
    return response.data.tenants // Backend returns { tenants: [...] }
  }

  async getCurrentTenant(): Promise<TenantWithRole> {
    const response = await this.client.get('/api/tenants/current')
    return response.data
  }

  async createTenant(data: CreateTenantRequest): Promise<TenantWithRole> {
    const response = await this.client.post('/api/tenants', data)
    return response.data
  }

  async switchTenant(tenantId: string): Promise<{ message: string }> {
    const response = await this.client.post('/api/tenants/switch', { tenant_id: tenantId })
    // Update localStorage with new tenant ID
    if (typeof window !== 'undefined') {
      localStorage.setItem('current_tenant_id', tenantId)
    }
    return response.data
  }

  async inviteMember(tenantId: string, email: string, role: string) {
    const response = await this.client.post(`/api/tenants/${tenantId}/members`, {
      email,
      role,
    })
    return response.data
  }
}

export const apiClient = new ApiClient()
