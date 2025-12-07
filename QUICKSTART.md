# Quick Start Guide

Get your SaaS Chatbot development environment running in minutes.

## Prerequisites

- **Node.js** 18+ and **pnpm** (or npm)
- **Python** 3.11+
- **Docker** and **Docker Compose**
- **Git**

## Step-by-Step Setup

### 1. Clone Repository

```bash
git clone <your-repo-url>
cd saas_chatbot
```

### 2. Environment Configuration

```bash
# Copy environment template
cp .env.example .env
```

**Required Environment Variables** (edit `.env`):
```env
# OpenAI API Key (required for RAG)
OPENAI_API_KEY=sk-your-openai-api-key

# Others use defaults for local development
```

### 3. Start Infrastructure Services

```bash
cd infra
docker-compose up -d
```

**Verify services:**
```bash
docker-compose ps
```

You should see:
- `saas_chatbot_postgres` - PostgreSQL with pgvector
- `saas_chatbot_redis` - Redis
- `saas_chatbot_minio` - MinIO (S3-compatible storage)

**Service URLs:**
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`
- MinIO API: `localhost:9000`
- MinIO Console: http://localhost:9001 (minioadmin/minioadmin)

### 4. Backend Setup

```bash
cd ../backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# Unix/macOS:
# source venv/bin/activate

# Install dependencies
pip install -r requirements/dev.txt

# Run database migrations
alembic upgrade head

# Start development server
python -muvicorn app.main:app --reload --port 8000
```

**Verify:**
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

### 5. Frontend Setup

Open a **new terminal** window:

```bash
cd frontend

# Install dependencies
pnpm install
# Or: npm install

# Start development server
pnpm dev
# Or: npm run dev
```

**Verify:**
- App: http://localhost:3000
- Landing page should display

---

## Development Workflow

### Starting Development

1. **Start infrastructure** (if not already running):
   ```bash
   cd infra
   docker-compose up -d
   ```

2. **Start backend** (in one terminal):
   ```bash
   cd backend
   .\venv\Scripts\Activate.ps1  # Windows
   uvicorn app.main:app --reload --port 8000
   ```

3. **Start frontend** (in another terminal):
   ```bash
   cd frontend
   pnpm dev
   ```

### Stopping Services

```bash
# Stop frontend/backend: Ctrl+C in terminal

# Stop infrastructure
cd infra
docker-compose down

# Stop and remove all data (WARNING: deletes database)
docker-compose down -v
```

---

## Common Commands

### Backend

```bash
# Install new package
pip install package-name
pip freeze > requirements/base.txt

# Format code
black app/ tests/

# Lint code
ruff check app/ tests/

# Run tests
pytest

# Create migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

### Frontend

```bash
# Install package
pnpm add package-name

# Format code
pnpm format

# Lint
pnpm lint

# Build for production
pnpm build

# Type check
pnpm type-check
```

### Docker

```bash
# View logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f postgres

# Restart service
docker-compose restart postgres

# Enter PostgreSQL shell
docker exec -it saas_chatbot_postgres psql -U postgres -d saas_chatbot_dev

# Enter Redis CLI
docker exec -it saas_chatbot_redis redis-cli
```

---

## Troubleshooting

### Backend won't start

**Error**: `Could not connect to database`
```bash
# Check PostgreSQL is running
docker-compose ps

# Check DATABASE_URL in .env
# Should be: postgresql://postgres:postgres@localhost:5432/saas_chatbot_dev

# Restart PostgreSQL
docker-compose restart postgres
```

**Error**: `Module not found`
```bash
# Ensure virtual environment is activated
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate      # Unix/macOS

# Reinstall dependencies
pip install -r requirements/dev.txt
```

### Frontend won't start

**Error**: `Cannot find module`
```bash
# Delete node_modules and reinstall
rm -rf node_modules
pnpm install
```

**Error**: `Port 3000 already in use`
```bash
# Use different port
pnpm dev -- -p 3001
```

### Database issues

**Reset database completely:**
```bash
cd infra
docker-compose down -v
docker-compose up -d

cd ../backend
alembic upgrade head
```

### Docker issues

**Error**: `Cannot connect to Docker daemon`
```bash
# Ensure Docker Desktop is running
# On Windows: Start Docker Desktop application
```

**Error**: `Port already allocated`
```bash
# Check what's using the port
# Windows:
netstat -ano | findstr :5432

# Stop the conflicting service or change port in docker-compose.yml
```

---

## Development Tips

1. **Use separate terminals** for backend and frontend to see logs
2. **Keep Docker Desktop running** for infrastructure services
3. **Activate virtual environment** every time you open a new terminal for backend
4. **Check logs** when something doesn't work: `docker-compose logs -f`
5. **Reset database** if migrations are broken: `docker-compose down -v`

---

## Next Steps

Once your environment is running:

1. **Explore the API**: http://localhost:8000/docs
2. **Browse the code**: Start with `frontend/app/page.tsx` and `backend/app/main.py`
3. **Read the docs**: Check `docs/` folder for architecture and API specs
4. **Start Sprint 1**: See `docs/sprints/sprint-planning.md`

---

## Getting Help

- **Documentation**: See `docs/` folder
- **Sprint Guide**: `docs/sprints/sprint-0-setup.md`
- **Architecture**: `docs/architecture/system-architecture.md`
- **API Reference**: `docs/api/rest-api.md`
- **Database Schema**: `docs/database/schema.md`

---

## Environment Overview

```
┌─────────────────────┐
│   http://localhost:3000   │  Frontend (Next.js)
└─────────────────────┘
          │
          │ API calls
          ▼
┌─────────────────────┐
│   http://localhost:8000   │  Backend (FastAPI)
└─────────────────────┘
          │
          ├──────────────┬──────────────┐
          ▼              ▼              ▼
    PostgreSQL        Redis         MinIO
   localhost:5432  localhost:6379  localhost:9000
```

**Happy coding! 🚀**
