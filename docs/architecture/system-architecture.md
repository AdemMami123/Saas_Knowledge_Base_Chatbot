# System Architecture

## Overview

Multi-tenant SaaS application for document-based chat using RAG (Retrieval Augmented Generation).

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         Frontend (Next.js)                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │  Auth    │  │Documents │  │   Chat   │  │ Settings │   │
│  │  Pages   │  │  Upload  │  │    UI    │  │ Billing  │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│         │              │              │              │       │
│         └──────────────┴──────────────┴──────────────┘       │
│                          │ API Client                        │
└──────────────────────────┼──────────────────────────────────┘
                           │ HTTPS/REST
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                      Backend (FastAPI)                       │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │   Auth   │  │ Tenants  │  │Documents │  │   Chat   │   │
│  │ Routes   │  │  Routes  │  │  Routes  │  │  Routes  │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│         │              │              │              │       │
│         └──────────────┴──────────────┴──────────────┘       │
│                          │ Services                          │
│         ┌────────────────┼────────────────┐                 │
│         ▼                ▼                ▼                  │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐             │
│  │   Auth   │    │Document  │    │   RAG    │             │
│  │ Service  │    │Ingestion │    │  Chain   │             │
│  └──────────┘    └──────────┘    └──────────┘             │
└──────────────────┬────────────────┬───────────┬────────────┘
                   │                │           │
        ┌──────────┴────────┐      │           │
        ▼                   ▼      ▼           ▼
┌──────────────┐    ┌──────────────────────────────┐
│ PostgreSQL   │    │        S3 Storage            │
│  + pgvector  │    │   (MinIO/S3/R2)             │
│              │    └──────────────────────────────┘
│ - Users      │
│ - Tenants    │    ┌──────────────────────────────┐
│ - Documents  │    │      Redis + Celery          │
│ - Chunks     │    │   (Background Jobs)          │
│ - Embeddings │    └──────────────────────────────┘
│ - Chat       │
└──────────────┘    ┌──────────────────────────────┐
                    │      OpenAI API              │
                    │   - Embeddings               │
                    │   - Chat Completion          │
                    └──────────────────────────────┘
```

## Technology Stack

### Frontend
- **Framework**: Next.js 14+ (App Router)
- **Language**: TypeScript
- **Styling**: Tailwind CSS + shadcn/ui
- **State**: React Query (server) + Zustand (client)
- **Auth**: NextAuth.js
- **Deployment**: Vercel

### Backend
- **Framework**: FastAPI
- **Language**: Python 3.11+
- **ORM**: SQLAlchemy 2.0 (async)
- **Migrations**: Alembic
- **RAG**: LangChain
- **LLM**: OpenAI GPT-4
- **Embeddings**: OpenAI text-embedding-3-small
- **Background Jobs**: Celery + Redis
- **Deployment**: Container host (Railway/Render)

### Data Layer
- **Database**: PostgreSQL 15+ with pgvector
- **Vector Store**: pgvector (integrated)
- **Cache**: Redis
- **Object Storage**: S3-compatible (MinIO local, S3/R2 prod)
- **Database Host**: Neon (production)

### External Services
- **AI**: OpenAI API
- **Payments**: Stripe or Lemon Squeezy
- **Email**: Resend or SMTP
- **Monitoring**: Sentry
- **Analytics**: PostHog (optional)

## Data Flow

### Document Upload Flow
```
1. User uploads file → Frontend
2. Frontend → POST /api/documents → Backend
3. Backend validates & stores in S3
4. Backend creates Document record (status: PENDING)
5. Backend queues Celery task for processing
6. Celery worker:
   - Downloads from S3
   - Extracts text (PDF/DOCX/etc.)
   - Chunks text
   - Generates embeddings (OpenAI)
   - Stores chunks + embeddings in PostgreSQL
   - Updates Document status (COMPLETED/FAILED)
```

### Chat Flow
```
1. User sends message → Frontend
2. Frontend → POST /api/chat → Backend
3. Backend:
   - Generates embedding for query
   - Retrieves relevant chunks (pgvector similarity search)
   - Constructs prompt with context
   - Calls OpenAI Chat Completion
   - Stores message in ChatSession
   - Returns response with sources
4. Frontend displays response + sources
```

## Multi-Tenancy Model

**Tenant Isolation**: Row-Level Security (RLS) via tenant_id foreign key

- Each User can belong to multiple Tenants
- TenantMember table manages roles (owner, admin, member, viewer)
- All documents, chunks, and chats are scoped to a Tenant
- API routes enforce tenant access via middleware

## Security

- **Authentication**: JWT tokens via NextAuth.js
- **Authorization**: Role-based access control (RBAC)
- **Data Isolation**: Tenant-scoped queries
- **API Security**: CORS, rate limiting, input validation
- **Storage**: Pre-signed URLs for S3 access
- **Database**: Encrypted at rest (managed provider)
- **Secrets**: Environment variables, never committed

## Scalability Considerations

- **Database**: Connection pooling, read replicas
- **Caching**: Redis for session, API responses
- **Background Jobs**: Celery workers can scale horizontally
- **Vector Search**: pgvector performs well up to millions of vectors
- **Storage**: S3 is infinitely scalable
- **Frontend**: Vercel Edge Network CDN

## Deployment Architecture

```
┌──────────────────┐
│   Vercel CDN     │  Frontend (Next.js)
└──────────────────┘
         │
         │ API calls
         ▼
┌──────────────────┐
│  Railway/Render  │  Backend (FastAPI)
│   + Celery       │
└──────────────────┘
         │
         ├─────────────┐
         ▼             ▼
┌──────────────┐  ┌──────────────┐
│     Neon     │  │  Redis Cloud │
│  PostgreSQL  │  │   or Upstash │
└──────────────┘  └──────────────┘
         │
         │
         ▼
┌──────────────────┐
│  S3 / R2 / S3    │  Object Storage
└──────────────────┘
```

## Future Enhancements

- **Horizontal Scaling**: Load balancer for multiple FastAPI instances
- **Advanced RAG**: Hybrid search (keyword + semantic), re-ranking
- **Real-time Chat**: WebSocket support for streaming responses
- **Integrations**: Notion, Confluence, Google Drive connectors
- **Analytics**: Usage dashboards, query analytics
- **Multi-LLM**: Support for Anthropic, Cohere, local models
