# Multi-Tenant SaaS Chatbot with RAG

A production-ready SaaS platform that enables teams to upload documents and interact with them using AI-powered chat with Retrieval Augmented Generation (RAG).

## 🏗️ Architecture Overview

- **Frontend**: Next.js 14+ (TypeScript, App Router)
- **Backend**: FastAPI (Python) + LangChain
- **Database**: PostgreSQL with pgvector extension
- **Storage**: S3-compatible object storage (local dev: MinIO)
- **Vector Store**: pgvector (integrated with PostgreSQL)
- **Deployment**: 
  - Frontend: Vercel
  - Backend: Container host (Railway, Render, etc.)
  - Database: Neon (managed Postgres)

## 📁 Project Structure

```
saas_chatbot/
├── frontend/          # Next.js application
│   ├── app/          # Next.js App Router pages
│   ├── components/   # React components
│   └── lib/          # Utilities and API clients
├── backend/          # FastAPI application
│   ├── app/          # Application code
│   ├── tests/        # Test suite
│   └── requirements/ # Python dependencies
├── infra/            # Infrastructure as code
│   ├── docker-compose.yml
│   └── deployment/   # Deployment configs
├── docs/             # Documentation
│   ├── architecture/ # Architecture diagrams
│   ├── api/          # API contracts
│   ├── database/     # DB schema
│   └── sprints/      # Sprint planning docs
├── .env.example      # Environment variable template
└── README.md         # This file
```

## 🚀 Quick Start

### Prerequisites

- Node.js 18+ and pnpm/npm
- Python 3.11+
- Neon account (free tier available)
- OpenAI API key

### Local Development Setup

1. **Clone and setup environment**
   ```bash
   git clone <your-repo-url>
   cd saas_chatbot
   cp .env.example .env
   # Edit .env with your local values
   ```

2. **Setup Backend**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements/dev.txt
   
   # Run migrations
   alembic upgrade head
   
   # Start server
   uvicorn app.main:app --reload --port 8000
   ```
   # Run migrations (creates tables in Neon)
   alembic upgrade head
   
   # Test database connection
   python test_db.py
   
   # Start server
   uvicorn app.main:app --reload --port 8000
4. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

**Note**: We use Neon (managed PostgreSQL) instead of local Docker. This means:
- ✅ No Docker setup required
See `.env.example` for all required environment variables. Key variables:

- `DATABASE_URL`: Neon PostgreSQL connection string (required)
- `OPENAI_API_KEY`: OpenAI API key for embeddings/chat (required)
- `NEXTAUTH_SECRET`: NextAuth.js secret (required)
- `S3_*`: S3-compatible storage credentials (optional for Sprint 1)
- `STRIPE_*`: Payment provider credentials (Sprint 5)
## 🔑 Environment Variables

See `.env.example` for all required environment variables. Key variables:

- `DATABASE_URL`: PostgreSQL connection string
- `OPENAI_API_KEY`: OpenAI API key for embeddings/chat
- `S3_*`: S3-compatible storage credentials
- `NEXTAUTH_SECRET`: NextAuth.js secret
- `STRIPE_*`: Payment provider credentials

## 📦 Tech Stack Details

### Frontend
- **Next.js 14+**: React framework with App Router
- **TypeScript**: Type safety
- **Tailwind CSS**: Styling
- **shadcn/ui**: UI component library
- **NextAuth.js**: Authentication
- **React Query**: Server state management
- **Zustand**: Client state management

## 🗓️ Development Workflow (VibeCode-Style Sprints)

We follow a sprint-based development workflow with clear deliverables:

- **Sprint 0**: Planning & repository setup ✅
- **Sprint 1**: Infrastructure & database setup ✅
- **Sprint 2**: Authentication & multi-tenancy
- **Sprint 3**: Document upload & ingestion pipeline
- **Sprint 4**: RAG implementation & chat interface
- **Sprint 5**: Workspace management & collaboration
- **Sprint 6**: Billing & subscription management
- **Sprint 7**: Production hardening & deployment
We follow a sprint-based development workflow with clear deliverables:

- **Sprint 0**: Planning & repository setup ✅
- **Sprint 1**: Authentication & multi-tenancy
- **Sprint 2**: Document upload & ingestion pipeline
- **Sprint 3**: RAG implementation & chat interface
- **Sprint 4**: Workspace management & collaboration
- **Sprint 5**: Billing & subscription management
- **Sprint 6**: Production hardening & deployment

See `docs/sprints/` for detailed sprint breakdowns.

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
pnpm test
```

## 📝 Contributing

1. Create a feature branch from `main`
2. Make your changes with clear commit messages
3. Add tests for new functionality
4. Submit a PR with a clear description

## 📄 License

[Your chosen license]

## 🔗 Links

- [Architecture Documentation](./docs/architecture/)
- [API Documentation](./docs/api/)
- [Database Schema](./docs/database/)
- [Sprint Plans](./docs/sprints/)
