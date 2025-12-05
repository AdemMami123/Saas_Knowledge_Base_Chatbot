import axios, { AxiosInstance, AxiosError } from 'axios'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

class ApiClient {
  private client: AxiosInstance

  constructor() {
    this.client = axios.create({
      baseURL: API_URL,
      headers: {
        'Content-Type': 'application/json',
      },
    })

    // Request interceptor to add auth token
    this.client.interceptors.request.use(
      (config) => {
        // Add auth token from session/cookie in Sprint 1
        // const token = getToken()
        // if (token) {
        //   config.headers.Authorization = `Bearer ${token}`
        // }
        return config
      },
      (error) => {
        return Promise.reject(error)
      }
    )

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => {
        // Handle common errors
        if (error.response?.status === 401) {
          // Handle unauthorized - redirect to login
          console.error('Unauthorized - redirecting to login')
        }
        return Promise.reject(error)
      }
    )
  }

  // Auth endpoints
  async login(email: string, password: string) {
    const response = await this.client.post('/api/auth/login', { email, password })
    return response.data
  }

  async logout() {
    const response = await this.client.post('/api/auth/logout')
    return response.data
  }

  async getCurrentUser() {
    const response = await this.client.get('/api/auth/me')
    return response.data
  }

  // Document endpoints
  async getDocuments(tenantId: string) {
    const response = await this.client.get(`/api/documents`, {
      params: { tenant_id: tenantId },
    })
    return response.data
  }

  async uploadDocument(tenantId: string, file: File) {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('tenant_id', tenantId)

    const response = await this.client.post('/api/documents', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
    return response.data
  }

  async deleteDocument(documentId: string) {
    const response = await this.client.delete(`/api/documents/${documentId}`)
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

  // Tenant endpoints
  async getTenants() {
    const response = await this.client.get('/api/tenants')
    return response.data
  }

  async createTenant(name: string) {
    const response = await this.client.post('/api/tenants', { name })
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
