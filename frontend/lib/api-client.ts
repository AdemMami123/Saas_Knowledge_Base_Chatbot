import axios, { AxiosInstance, AxiosError } from 'axios'
import type {
  User,
  Tenant,
  TenantWithRole,
  AuthResponse,
  RegisterRequest,
  LoginRequest,
  CreateTenantRequest,
} from './types'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000'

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
          // Handle unauthorized - redirect to login
          if (typeof window !== 'undefined' && !window.location.pathname.includes('/login')) {
            console.error('Unauthorized - redirecting to login')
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
