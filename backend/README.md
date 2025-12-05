# SaaS Chatbot Backend API

Production-ready FastAPI backend with authentication, multi-tenancy, RAG capabilities, and role-based access control.

## 🚀 Quick Start

### 1. Install & Configure

```powershell
# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
cp .env.example .env
# Edit .env with your Neon PostgreSQL credentials
```

### 2. Run Server

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

### 3. Test API

```powershell
.\quick_test.ps1
```

**Server**: http://127.0.0.1:8000  
**API Docs**: http://127.0.0.1:8000/docs

## ✅ Sprint 2 Complete

- ✅ Email/password authentication with JWT
- ✅ HTTP-only cookie-based sessions
- ✅ Multi-tenant architecture
- ✅ Role-based access control (MEMBER/ADMIN/OWNER)
- ✅ Tenant management APIs
- ✅ Secure password hashing with bcrypt

See [SPRINT2_COMPLETE.md](./SPRINT2_COMPLETE.md) for complete documentation.

## Tech Stack

- **FastAPI** - Modern Python web framework
- **SQLAlchemy 2.0** - ORM with async support
- **PostgreSQL + pgvector** - Database with vector search
- **LangChain** - RAG orchestration framework
- **OpenAI** - Embeddings and LLM
- **Celery** - Background job processing
- **Redis** - Caching and job queue
- **Alembic** - Database migrations
- **Boto3** - S3-compatible storage

## Getting Started

1. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements/dev.txt
   ```

3. **Set up environment variables**
   ```bash
   cp ../.env.example .env
   # Edit .env with your values
   ```

4. **Configure Neon Database**
   
   We use **Neon** (managed PostgreSQL) instead of local Docker:
   - pgvector extension pre-installed
   - No local setup needed
   - Production-ready from day 1
   
   Update `.env` with your Neon connection string:
   ```env
   DATABASE_URL=postgresql://neondb_owner:...@...neon.tech/neondb?sslmode=require
   ```

5. **Run migrations**
   ```bash
   alembic upgrade head
   ```

6. **Start development server**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

7. **Test database connection**
   ```bash
   python test_db.py
   ```

8. **Access API**
   - API: http://localhost:8000
   - Docs: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

## Project Structure

```
backend/
├── app/
│   ├── main.py              # FastAPI app entry point
│   ├── core/                # Core functionality
│   │   ├── config.py       # Settings and configuration
│   │   ├── security.py     # Auth utilities
│   │   └── logging.py      # Logging setup
│   ├── api/                 # API routes
│   │   └── routes/         # Route modules (Sprint 1+)
│   │       ├── auth.py
│   │       ├── tenants.py
│   │       ├── documents.py
│   │       ├── chat.py
│   │       └── billing.py
│   ├── db/                  # Database
│   │   ├── session.py      # DB session management
│   │   └── models.py       # SQLAlchemy models
│   ├── rag/                 # RAG implementation (Sprint 3)
│   │   ├── loaders.py      # Document loaders
│   │   ├── chunking.py     # Text chunking
│   │   ├── embeddings.py   # Embedding generation
│   │   ├── retriever.py    # Vector retrieval
│   │   └── chain.py        # LangChain chain
│   └── workers/             # Background jobs (Sprint 2)
│       └── tasks.py        # Celery tasks
├── tests/                   # Test suite
│   ├── test_api/
│   └── test_rag/
├── alembic/                 # Database migrations
│   ├── versions/
│   └── env.py
├── requirements/            # Dependencies
│   ├── base.txt
│   └── dev.txt
├── pyproject.toml          # Project configuration
└── README.md               # This file
```

## Database Migrations

```bash
# Create a new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_api/test_auth.py
```

## Code Quality

```bash
# Format code
black app/ tests/

# Lint code
ruff check app/ tests/

# Type checking
mypy app/
```

## Sprint Progress

- ✅ Sprint 0: Project structure setup
- ⏳ Sprint 1: Authentication & multi-tenancy
- ⏳ Sprint 2: Document upload & ingestion
- ⏳ Sprint 3: RAG implementation
- ⏳ Sprint 4: Workspace management
- ⏳ Sprint 5: Billing integration

## Environment Variables

See `../.env.example` for all required environment variables.

Key variables:
- `DATABASE_URL` - PostgreSQL connection string
- `OPENAI_API_KEY` - OpenAI API key
- `REDIS_URL` - Redis connection string
- `S3_*` - S3-compatible storage credentials
