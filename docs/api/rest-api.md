# API Contract

REST API specification for the SaaS Chatbot backend.

**Base URL**: `http://localhost:8000/api` (development)

---

## Authentication

All endpoints (except auth endpoints) require a Bearer token in the Authorization header:

```
Authorization: Bearer <jwt_token>
```

---

## Endpoints

### Authentication

#### POST /auth/register
Register a new user account.

**Request:**
```json
{
  "email": "user@example.com",
  "password": "SecurePassword123!",
  "full_name": "John Doe"
}
```

**Response:** `201 Created`
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "full_name": "John Doe",
  "created_at": "2025-12-05T10:00:00Z"
}
```

---

#### POST /auth/login
Authenticate user and receive JWT token.

**Request:**
```json
{
  "email": "user@example.com",
  "password": "SecurePassword123!"
}
```

**Response:** `200 OK`
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 86400
}
```

---

#### GET /auth/me
Get current authenticated user.

**Response:** `200 OK`
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "full_name": "John Doe",
  "tenants": [
    {
      "id": "tenant-uuid",
      "name": "My Workspace",
      "role": "owner"
    }
  ]
}
```

---

### Tenants (Workspaces)

#### GET /tenants
List all tenants for current user.

**Response:** `200 OK`
```json
{
  "tenants": [
    {
      "id": "uuid",
      "name": "My Workspace",
      "slug": "my-workspace",
      "plan": "pro",
      "role": "owner",
      "member_count": 5,
      "document_count": 42,
      "created_at": "2025-12-01T10:00:00Z"
    }
  ]
}
```

---

#### POST /tenants
Create a new tenant (workspace).

**Request:**
```json
{
  "name": "My New Workspace"
}
```

**Response:** `201 Created`
```json
{
  "id": "uuid",
  "name": "My New Workspace",
  "slug": "my-new-workspace",
  "plan": "free",
  "role": "owner",
  "created_at": "2025-12-05T10:00:00Z"
}
```

---

#### GET /tenants/{tenant_id}
Get tenant details.

**Response:** `200 OK`
```json
{
  "id": "uuid",
  "name": "My Workspace",
  "slug": "my-workspace",
  "plan": "pro",
  "is_active": true,
  "members": [
    {
      "user_id": "uuid",
      "email": "user@example.com",
      "full_name": "John Doe",
      "role": "owner",
      "joined_at": "2025-12-01T10:00:00Z"
    }
  ],
  "created_at": "2025-12-01T10:00:00Z"
}
```

---

#### POST /tenants/{tenant_id}/members
Invite a member to the tenant.

**Request:**
```json
{
  "email": "newuser@example.com",
  "role": "member"
}
```

**Response:** `201 Created`
```json
{
  "id": "uuid",
  "email": "newuser@example.com",
  "role": "member",
  "invited_at": "2025-12-05T10:00:00Z"
}
```

---

### Documents

#### GET /documents
List documents for a tenant.

**Query Parameters:**
- `tenant_id` (required): Tenant UUID
- `status` (optional): Filter by status (pending, processing, completed, failed)
- `limit` (optional, default=50): Number of results
- `offset` (optional, default=0): Pagination offset

**Response:** `200 OK`
```json
{
  "documents": [
    {
      "id": "uuid",
      "name": "Product Spec.pdf",
      "file_type": "pdf",
      "file_size": 2048576,
      "status": "completed",
      "chunk_count": 42,
      "uploaded_by": {
        "id": "uuid",
        "email": "user@example.com"
      },
      "created_at": "2025-12-04T14:30:00Z"
    }
  ],
  "total": 1,
  "limit": 50,
  "offset": 0
}
```

---

#### POST /documents
Upload a new document.

**Request:** `multipart/form-data`
- `file`: File upload (PDF, DOCX, TXT)
- `tenant_id`: Tenant UUID

**Response:** `201 Created`
```json
{
  "id": "uuid",
  "name": "Product Spec.pdf",
  "file_type": "pdf",
  "file_size": 2048576,
  "status": "pending",
  "created_at": "2025-12-05T10:00:00Z"
}
```

---

#### POST /documents/url
Add document from URL.

**Request:**
```json
{
  "tenant_id": "uuid",
  "url": "https://example.com/article"
}
```

**Response:** `201 Created`
```json
{
  "id": "uuid",
  "name": "Article Title",
  "file_type": "url",
  "url": "https://example.com/article",
  "status": "pending",
  "created_at": "2025-12-05T10:00:00Z"
}
```

---

#### GET /documents/{document_id}
Get document details.

**Response:** `200 OK`
```json
{
  "id": "uuid",
  "name": "Product Spec.pdf",
  "file_type": "pdf",
  "file_size": 2048576,
  "status": "completed",
  "chunk_count": 42,
  "error_message": null,
  "uploaded_by": {
    "id": "uuid",
    "email": "user@example.com"
  },
  "created_at": "2025-12-04T14:30:00Z",
  "updated_at": "2025-12-04T14:35:00Z"
}
```

---

#### DELETE /documents/{document_id}
Delete a document and its chunks.

**Response:** `204 No Content`

---

### Chat

#### POST /chat
Send a chat message and get AI response.

**Request:**
```json
{
  "tenant_id": "uuid",
  "message": "What are the key features of the product?",
  "session_id": "uuid" // optional, creates new session if omitted
}
```

**Response:** `200 OK`
```json
{
  "session_id": "uuid",
  "message": {
    "id": "uuid",
    "role": "assistant",
    "content": "Based on the documents, the key features are...",
    "sources": [
      {
        "document_id": "uuid",
        "document_name": "Product Spec.pdf",
        "chunk_content": "Relevant excerpt from document...",
        "similarity": 0.89
      }
    ],
    "created_at": "2025-12-05T10:00:00Z"
  }
}
```

---

#### GET /chat/sessions
List chat sessions for a tenant.

**Query Parameters:**
- `tenant_id` (required): Tenant UUID
- `limit` (optional, default=20)
- `offset` (optional, default=0)

**Response:** `200 OK`
```json
{
  "sessions": [
    {
      "id": "uuid",
      "title": "Product features discussion",
      "message_count": 8,
      "last_message_at": "2025-12-05T10:00:00Z",
      "created_at": "2025-12-05T09:00:00Z"
    }
  ],
  "total": 1
}
```

---

#### GET /chat/sessions/{session_id}
Get chat session with messages.

**Response:** `200 OK`
```json
{
  "id": "uuid",
  "title": "Product features discussion",
  "tenant_id": "uuid",
  "user_id": "uuid",
  "messages": [
    {
      "id": "uuid",
      "role": "user",
      "content": "What are the key features?",
      "created_at": "2025-12-05T09:00:00Z"
    },
    {
      "id": "uuid",
      "role": "assistant",
      "content": "The key features are...",
      "sources": [...],
      "created_at": "2025-12-05T09:00:05Z"
    }
  ],
  "created_at": "2025-12-05T09:00:00Z"
}
```

---

#### DELETE /chat/sessions/{session_id}
Delete a chat session.

**Response:** `204 No Content`

---

### Billing (Sprint 5)

#### GET /billing/subscription
Get current subscription details.

**Query Parameters:**
- `tenant_id` (required)

**Response:** `200 OK`
```json
{
  "plan": "pro",
  "status": "active",
  "current_period_end": "2026-01-05T00:00:00Z",
  "cancel_at_period_end": false
}
```

---

#### POST /billing/create-checkout
Create Stripe checkout session.

**Request:**
```json
{
  "tenant_id": "uuid",
  "plan": "pro"
}
```

**Response:** `200 OK`
```json
{
  "checkout_url": "https://checkout.stripe.com/..."
}
```

---

#### POST /billing/webhook
Stripe webhook endpoint (internal use).

**Headers:**
- `Stripe-Signature`: Webhook signature

**Response:** `200 OK`

---

## Error Responses

All error responses follow this format:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable error message",
    "details": {}  // optional additional context
  }
}
```

### Common Error Codes

| Status | Code                  | Description                        |
|--------|-----------------------|------------------------------------|
| 400    | VALIDATION_ERROR      | Invalid request data               |
| 401    | UNAUTHORIZED          | Missing or invalid auth token      |
| 403    | FORBIDDEN             | Insufficient permissions           |
| 404    | NOT_FOUND             | Resource not found                 |
| 409    | CONFLICT              | Resource already exists            |
| 422    | UNPROCESSABLE_ENTITY  | Validation failed                  |
| 429    | RATE_LIMIT_EXCEEDED   | Too many requests                  |
| 500    | INTERNAL_SERVER_ERROR | Server error                       |

---

## Rate Limiting

- **Default**: 100 requests per minute per user
- **Document Upload**: 10 uploads per hour per tenant
- **Chat**: 60 messages per minute per tenant

Rate limit headers:
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1733400000
```

---

## Versioning

API version is specified in the URL path:
- v1: `/api/v1/...` (current)

Breaking changes will require a new version.
