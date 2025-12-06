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

// Chat/RAG Types
export interface ChatRequest {
  question: string
  conversation_id?: string
  document_ids?: string[]
}

export interface SourceReference {
  document_id: string
  document_title: string
  chunk_content: string
  similarity?: number
}

export interface ChatResponse {
  id: string
  question: string
  answer: string
  sources: SourceReference[]
  tokens_used: number
  created_at: string
}

export interface ConversationResponse {
  id: string
  title: string
  created_at: string
  updated_at: string
  message_count?: number
}

export interface ConversationWithMessages extends ConversationResponse {
  messages: ChatMessage[]
}

export interface ChatMessage {
  id: string
  conversation_id: string
  role: 'user' | 'assistant'
  content: string
  sources_data?: Record<string, any>
  created_at: string
}

export interface UsageStats {
  messages_used: number
  messages_limit: number
  documents_used: number
  documents_limit: number
  storage_used_mb: number
  storage_limit_mb: number
  plan_name: string
}

export interface StreamEvent {
  type: 'token' | 'sources' | 'conversation_id' | 'done' | 'error'
  content?: string | any[]
}

