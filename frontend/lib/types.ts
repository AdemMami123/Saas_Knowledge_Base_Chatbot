// Type definitions matching backend schemas

export interface User {
  id: string
  email: string
  full_name: string
  auth_provider: 'local' | 'google' | 'github'
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface Tenant {
  id: string
  name: string
  slug: string
  plan_id: string
  is_active: boolean
  created_at: string
  updated_at: string
  user_role?: 'OWNER' | 'ADMIN' | 'MEMBER'
}

export interface TenantWithRole extends Tenant {
  user_role: 'OWNER' | 'ADMIN' | 'MEMBER'
}

export interface AuthResponse {
  user: User
  tenant: TenantWithRole
}

export interface RegisterRequest {
  email: string
  password: string
  full_name: string
}

export interface LoginRequest {
  email: string
  password: string
}

export interface CreateTenantRequest {
  name: string
  slug?: string
}

export interface SwitchTenantRequest {
  tenant_id: string
}

export interface ApiError {
  detail: string
}

export interface Document {
  id: string
  tenant_id: string
  title: string
  type: 'pdf' | 'docx' | 'txt'
  storage_path: string
  file_size: number
  status: 'pending' | 'processing' | 'completed' | 'failed'
  error_message?: string
  chunk_count: number
  uploaded_by?: string
  created_at: string
  updated_at: string
}

export interface DocumentListResponse {
  documents: Document[]
  total: number
}
