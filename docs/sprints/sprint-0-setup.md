# Sprint 0: Planning & Repository Setup

**Goal**: Establish project foundation with complete repository structure, documentation, and development environment setup.

**Duration**: 1-2 days

**Status**: ✅ COMPLETED

---

## Sprint Objectives

1. ✅ Create monorepo structure with frontend, backend, infra, and docs
2. ✅ Set up development environment configuration
3. ✅ Document architecture, database schema, and API contracts
4. ✅ Establish development workflow and conventions
5. ✅ Prepare for Sprint 1 (Authentication & multi-tenancy)

---

## Deliverables Checklist

### Root Level
- ✅ `README.md` - Project overview and quick start guide
- ✅ `.env.example` - Environment variable template
- ✅ `.gitignore` - Git ignore patterns for Python, Node, Docker

### Frontend (`frontend/`)
- ✅ `package.json` - Dependencies and scripts
- ✅ `tsconfig.json` - TypeScript configuration
- ✅ `next.config.js` - Next.js configuration
- ✅ `tailwind.config.js` - Tailwind CSS configuration
- ✅ `app/layout.tsx` - Root layout with fonts
- ✅ `app/page.tsx` - Landing page
- ✅ `app/globals.css` - Global styles with Tailwind
- ✅ `app/(auth)/sign-in/page.tsx` - Sign-in page placeholder
- ✅ `app/(auth)/sign-up/page.tsx` - Sign-up page placeholder
- ✅ `app/dashboard/layout.tsx` - Dashboard layout with sidebar
- ✅ `app/dashboard/page.tsx` - Dashboard overview
- ✅ `app/dashboard/documents/page.tsx` - Documents list page
- ✅ `app/dashboard/chat/page.tsx` - Chat interface page
- ✅ `app/dashboard/settings/page.tsx` - Workspace settings page
- ✅ `app/dashboard/billing/page.tsx` - Billing & subscription page
- ✅ `lib/api-client.ts` - API client wrapper
- ✅ `lib/config.ts` - Frontend configuration
- ✅ `README.md` - Frontend-specific documentation

### Backend (`backend/`)
- ✅ `pyproject.toml` - Python project configuration
- ✅ `requirements/base.txt` - Production dependencies
- ✅ `requirements/dev.txt` - Development dependencies
- ✅ `app/main.py` - FastAPI application entry point
- ✅ `app/core/config.py` - Settings management
- ✅ `app/core/security.py` - Auth utilities (JWT, password hashing)
- ✅ `app/core/logging.py` - Logging configuration
- ✅ `app/db/session.py` - Database session management
- ✅ `app/db/models.py` - SQLAlchemy models
- ✅ `alembic.ini` - Alembic configuration
- ✅ `alembic/env.py` - Alembic environment setup
- ✅ `alembic/versions/001_initial.py` - Initial migration
- ✅ `README.md` - Backend-specific documentation

### Infrastructure (`infra/`)
- ✅ `docker-compose.yml` - Local development services
- ✅ `init-scripts/01-init-extensions.sh` - PostgreSQL initialization
- ✅ `README.md` - Infrastructure documentation

### Documentation (`docs/`)
- ✅ `architecture/system-architecture.md` - High-level architecture
- ✅ `database/schema.md` - Database schema with ERD
- ✅ `api/rest-api.md` - REST API specification
- ✅ `sprints/sprint-0-setup.md` - This document

---

## Setup Instructions

### 1. Clone Repository
```bash
git clone <your-repo-url>
cd saas_chatbot
```

### 2. Environment Setup
```bash
# Copy environment template
cp .env.example .env

# Edit .env with your values (OpenAI API key, etc.)
```

### 3. Start Infrastructure Services
```bash
cd infra
docker-compose up -d

# Verify services are running
docker-compose ps
```

Expected services:
- PostgreSQL on port 5432
- Redis on port 6379
- MinIO on ports 9000 (API) and 9001 (console)

### 4. Backend Setup
```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Activate (Unix/macOS)
source venv/bin/activate

# Install dependencies
pip install -r requirements/dev.txt

# Run migrations
alembic upgrade head

# Start server
uvicorn app.main:app --reload --port 8000
```

Verify: http://localhost:8000/health should return `{"status": "healthy"}`

### 5. Frontend Setup
```bash
cd frontend

# Install dependencies
pnpm install

# Start development server
pnpm dev
```

Verify: http://localhost:3000 should show the landing page

---

## Verification Checklist

### Infrastructure
- [ ] PostgreSQL container running and accessible
- [ ] Redis container running
- [ ] MinIO container running, console accessible at http://localhost:9001
- [ ] `documents` bucket created in MinIO

### Backend
- [ ] Virtual environment activated
- [ ] All dependencies installed without errors
- [ ] Database migrations applied successfully
- [ ] FastAPI server starts without errors
- [ ] http://localhost:8000 returns project info
- [ ] http://localhost:8000/docs shows Swagger UI
- [ ] Health check endpoint returns successful response

### Frontend
- [ ] Dependencies installed without errors
- [ ] Development server starts without errors
- [ ] http://localhost:3000 shows landing page
- [ ] No console errors in browser
- [ ] Tailwind CSS styles applied correctly
- [ ] All placeholder pages accessible (auth, dashboard, etc.)

### Documentation
- [ ] Architecture diagram is clear and comprehensive
- [ ] Database schema ERD is accurate
- [ ] API contract documents all planned endpoints
- [ ] README files provide clear instructions

---

## Project Structure Validation

Run this to verify the complete structure:

```bash
# PowerShell
tree /F

# Unix/macOS
tree
```

Expected structure:
```
saas_chatbot/
├── frontend/
│   ├── app/
│   │   ├── (auth)/
│   │   ├── dashboard/
│   │   ├── layout.tsx
│   │   ├── page.tsx
│   │   └── globals.css
│   ├── lib/
│   ├── package.json
│   ├── tsconfig.json
│   ├── next.config.js
│   └── tailwind.config.js
├── backend/
│   ├── app/
│   │   ├── core/
│   │   ├── db/
│   │   └── main.py
│   ├── alembic/
│   ├── requirements/
│   ├── pyproject.toml
│   └── alembic.ini
├── infra/
│   ├── docker-compose.yml
│   └── init-scripts/
├── docs/
│   ├── architecture/
│   ├── database/
│   ├── api/
│   └── sprints/
├── .env.example
├── .gitignore
└── README.md
```

---

## Next Steps (Sprint 1 Preview)

Sprint 1 will implement authentication and multi-tenancy:

1. **NextAuth.js Integration**
   - Configure providers (email/password, Google, GitHub)
   - Session management
   - Protected routes

2. **Backend Authentication**
   - JWT token generation and validation
   - Password hashing and verification
   - User registration and login endpoints

3. **Multi-Tenancy Foundation**
   - Tenant creation workflow
   - User-tenant membership management
   - Tenant context in frontend
   - Row-level tenant isolation in backend

4. **Database**
   - Complete initial migration (users, tenants, tenant_members)
   - Seed data for development

5. **Testing**
   - Basic auth flow tests
   - API endpoint tests
   - Frontend component tests

**Sprint 1 Estimated Duration**: 3-5 days

---

## Success Criteria

Sprint 0 is complete when:

✅ All files in deliverables checklist are created  
✅ Development environment can be set up following documentation  
✅ All services start without errors  
✅ Frontend displays correctly at http://localhost:3000  
✅ Backend API responds at http://localhost:8000  
✅ Documentation is comprehensive and accurate  
✅ Team can begin Sprint 1 development immediately  

---

## Notes & Decisions

### Technology Choices

**Frontend**:
- Next.js 14+ for modern React with App Router
- TypeScript for type safety
- Tailwind CSS for rapid UI development
- shadcn/ui for consistent components (to be added in Sprint 1)

**Backend**:
- FastAPI for high-performance async Python
- SQLAlchemy 2.0 for modern ORM with async support
- LangChain for RAG orchestration
- OpenAI for embeddings and LLM

**Database**:
- PostgreSQL with pgvector for unified data and vector storage
- Avoids complexity of separate vector databases

**Deployment**:
- Vercel for frontend (automatic deployments, edge network)
- Railway/Render for backend (containerized, easy scaling)
- Neon for managed PostgreSQL (generous free tier, good performance)

### Development Workflow

We follow a **VibeCode-style sprint workflow**:
- Short, focused sprints (3-7 days)
- Clear deliverables for each sprint
- Incremental development with working features
- Documentation alongside code
- Regular testing and validation

### File Organization

- **Monorepo**: All code in single repository for easier coordination
- **Separation of concerns**: Clear boundaries between frontend, backend, infra
- **Documentation-first**: Write docs before/during implementation
- **Environment variables**: Template provided, never commit secrets

---

## Troubleshooting

### Common Issues

**Issue**: PostgreSQL container fails to start  
**Solution**: Check if port 5432 is already in use. Stop existing PostgreSQL instances.

**Issue**: Backend can't connect to database  
**Solution**: Verify DATABASE_URL in .env matches docker-compose settings

**Issue**: Frontend API calls fail  
**Solution**: Ensure NEXT_PUBLIC_API_URL in .env points to running backend

**Issue**: Python dependencies fail to install  
**Solution**: Ensure Python 3.11+ is installed. Try upgrading pip: `pip install --upgrade pip`

**Issue**: pnpm command not found  
**Solution**: Install pnpm: `npm install -g pnpm` or use npm instead

---

## Sprint Retrospective

### What Went Well
- Clear project structure established
- Comprehensive documentation created
- All services configured and tested
- Development environment reproducible

### Improvements for Next Sprint
- Add automated linting and formatting on commit
- Create docker-compose for full stack (optional)
- Add health checks for all services
- Consider adding pre-commit hooks

---

**Sprint Completed**: December 5, 2025  
**Next Sprint**: Sprint 1 - Authentication & Multi-tenancy  
**Sprint 1 Start Date**: TBD
