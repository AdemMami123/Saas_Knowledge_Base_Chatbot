# Sprint 1: Infrastructure & Database

**Duration**: 3-4 days  
**Status**: IN PROGRESS

---

## Goals

- ✅ PostgreSQL with pgvector running (using Neon)
- ✅ Backend connected to database
- ✅ Complete schema implemented with migrations
- ✅ All core tables created

---

## Database Setup (Neon)

### ✅ Neon Configuration

We're using **Neon** as our managed PostgreSQL provider instead of local Docker.

**Connection String**:
```
postgresql://neondb_owner:npg_beha82tqxmGD@ep-sweet-hat-ahtafwau-pooler.c-3.us-east-1.aws.neon.tech/neondb?sslmode=require
```

**Advantages of Neon**:
- ✅ pgvector extension already available
- ✅ Automatic backups
- ✅ Serverless scaling
- ✅ No local Docker setup needed
- ✅ Production-ready from day 1

### Environment Configuration

Update your `.env` file:

```bash
# Copy the example
cp .env.example .env

# Your .env should have:
DATABASE_URL=postgresql://neondb_owner:npg_beha82tqxmGD@ep-sweet-hat-ahtafwau-pooler.c-3.us-east-1.aws.neon.tech/neondb?sslmode=require
```

---

## Database Schema

### Core Tables

#### 1. **plans**
Subscription plan definitions

| Column                  | Type    | Description                    |
|-------------------------|---------|--------------------------------|
| id                      | UUID    | Primary key                    |
| name                    | STRING  | Plan name (free/starter/pro)   |
| max_documents           | INTEGER | Document limit                 |
| max_storage_mb          | INTEGER | Storage limit in MB            |
| max_messages_per_month  | INTEGER | Monthly message limit          |
| max_members             | INTEGER | Team member limit              |
| price_monthly           | FLOAT   | Monthly price                  |
| price_yearly            | FLOAT   | Yearly price                   |
| features                | JSONB   | Additional features            |

**Default Plans**:
- **Free**: 10 docs, 100MB, 100 msgs/mo, 1 member, $0
- **Starter**: 100 docs, 5GB, 1K msgs/mo, 5 members, $29/mo
- **Pro**: Unlimited, $99/mo

---

#### 2. **users**
User accounts

| Column            | Type     | Description                        |
|-------------------|----------|------------------------------------|
| id                | UUID     | Primary key                        |
| email             | STRING   | Unique email                       |
| hashed_password   | STRING   | Bcrypt hash (nullable for OAuth)   |
| full_name         | STRING   | User's name                        |
| auth_provider     | STRING   | google, github, email              |
| auth_provider_id  | STRING   | OAuth provider user ID             |
| is_active         | BOOLEAN  | Account status                     |
| created_at        | DATETIME | Registration time                  |
| updated_at        | DATETIME | Last update                        |

---

#### 3. **tenants**
Workspaces/Organizations

| Column       | Type     | Description                 |
|--------------|----------|-----------------------------|
| id           | UUID     | Primary key                 |
| name         | STRING   | Workspace name              |
| slug         | STRING   | URL-friendly identifier     |
| plan_id      | UUID     | FK → plans.id               |
| active_until | DATETIME | Subscription expiry         |
| is_active    | BOOLEAN  | Workspace status            |
| created_at   | DATETIME | Creation time               |
| updated_at   | DATETIME | Last update                 |

---

#### 4. **memberships**
User-Tenant relationships

| Column     | Type     | Description                      |
|------------|----------|----------------------------------|
| id         | UUID     | Primary key                      |
| user_id    | UUID     | FK → users.id                    |
| tenant_id  | UUID     | FK → tenants.id                  |
| role       | ENUM     | owner, admin, member             |
| created_at | DATETIME | Membership start                 |

**Unique constraint**: (user_id, tenant_id)

---

#### 5. **documents**
Uploaded documents

| Column       | Type     | Description                      |
|--------------|----------|----------------------------------|
| id           | UUID     | Primary key                      |
| tenant_id    | UUID     | FK → tenants.id                  |
| title        | STRING   | Document name                    |
| type         | STRING   | pdf, docx, txt, url              |
| storage_path | STRING   | S3 key or URL                    |
| file_size    | INTEGER  | Size in bytes                    |
| status       | ENUM     | pending/processing/completed/failed |
| error_message| TEXT     | Error details                    |
| chunk_count  | INTEGER  | Number of chunks                 |
| uploaded_by  | UUID     | FK → users.id                    |
| created_at   | DATETIME | Upload time                      |
| updated_at   | DATETIME | Last update                      |

**Index**: (tenant_id, status)

---

#### 6. **document_chunks**
Text chunks from documents

| Column       | Type     | Description                      |
|--------------|----------|----------------------------------|
| id           | UUID     | Primary key                      |
| tenant_id    | UUID     | FK → tenants.id                  |
| document_id  | UUID     | FK → documents.id                |
| chunk_index  | INTEGER  | Sequential number                |
| content      | TEXT     | Chunk text                       |
| metadata     | JSONB    | Page, section, etc.              |
| created_at   | DATETIME | Creation time                    |

**Indexes**: 
- (document_id, chunk_index)
- (tenant_id)

---

#### 7. **embeddings** ⭐
Vector embeddings for RAG

| Column     | Type         | Description                      |
|------------|--------------|----------------------------------|
| id         | UUID         | Primary key                      |
| tenant_id  | UUID         | FK → tenants.id                  |
| chunk_id   | UUID         | FK → document_chunks.id (unique) |
| embedding  | VECTOR(1536) | pgvector column                  |
| created_at | DATETIME     | Creation time                    |

**Vector Index**: 
```sql
CREATE INDEX ix_embeddings_vector ON embeddings 
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);
```

**Similarity Search**:
```sql
SELECT e.*, c.content, 
       1 - (e.embedding <=> query_vector) AS similarity
FROM embeddings e
JOIN document_chunks c ON c.id = e.chunk_id
WHERE e.tenant_id = $1
ORDER BY e.embedding <=> query_vector
LIMIT 10;
```

---

#### 8. **conversations**
Chat threads

| Column     | Type     | Description                      |
|------------|----------|----------------------------------|
| id         | UUID     | Primary key                      |
| tenant_id  | UUID     | FK → tenants.id                  |
| user_id    | UUID     | FK → users.id                    |
| title      | STRING   | Auto-generated title             |
| created_at | DATETIME | Start time                       |
| updated_at | DATETIME | Last message time                |

**Index**: (tenant_id, user_id)

---

#### 9. **messages**
Individual chat messages

| Column          | Type     | Description                      |
|-----------------|----------|----------------------------------|
| id              | UUID     | Primary key                      |
| conversation_id | UUID     | FK → conversations.id            |
| sender          | STRING   | user, assistant, system          |
| content         | TEXT     | Message text                     |
| sources         | JSONB    | Source chunks and docs           |
| created_at      | DATETIME | Message time                     |

**Index**: (conversation_id, created_at)

---

#### 10. **usage_events**
Usage tracking for billing

| Column     | Type     | Description                      |
|------------|----------|----------------------------------|
| id         | UUID     | Primary key                      |
| tenant_id  | UUID     | FK → tenants.id                  |
| type       | STRING   | Event type                       |
| amount     | INTEGER  | Quantity                         |
| metadata   | JSONB    | Additional context               |
| created_at | DATETIME | Event time                       |

**Event Types**:
- `document_upload`
- `message_sent`
- `storage_used`

**Index**: (tenant_id, type, created_at)

---

## Backend Setup

### 1. Install Dependencies

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate
.\venv\Scripts\Activate.ps1  # Windows PowerShell

# Install
pip install -r requirements/dev.txt
```

### 2. Run Migrations

```bash
# Apply migrations to Neon database
alembic upgrade head
```

**Expected Output**:
```
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.runtime.migration] Running upgrade  -> 001, Initial Sprint 1 migration
```

### 3. Verify Schema

Connect to Neon and verify:

```bash
psql 'postgresql://neondb_owner:npg_beha82tqxmGD@ep-sweet-hat-ahtafwau-pooler.c-3.us-east-1.aws.neon.tech/neondb?sslmode=require'
```

```sql
-- List tables
\dt

-- Check pgvector extension
SELECT * FROM pg_extension WHERE extname = 'vector';

-- Verify plans data
SELECT * FROM plans;

-- Check embeddings table structure
\d embeddings
```

### 4. Start Backend

```bash
uvicorn app.main:app --reload --port 8000
```

**Verify**:
- http://localhost:8000 - API info
- http://localhost:8000/docs - Swagger UI
- http://localhost:8000/health - Health check

---

## Optional: Local Docker (Alternative)

If you want to run PostgreSQL locally for testing, the docker-compose is still available:

```bash
cd infra
docker-compose up -d postgres
```

Update `.env` to use local database:
```
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/saas_chatbot_dev
```

---

## Migration Management

### Create New Migration

```bash
alembic revision --autogenerate -m "Add new column"
```

### Apply Migrations

```bash
# Upgrade to latest
alembic upgrade head

# Upgrade one version
alembic upgrade +1

# Downgrade one version
alembic downgrade -1

# Show current version
alembic current

# Show migration history
alembic history
```

---

## Testing Database Connection

Create a test script: `backend/test_db.py`

```python
import asyncio
from app.db.session import engine
from app.db.models import User, Tenant, Plan
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session_maker


async def test_connection():
    """Test database connection and query"""
    async with async_session_maker() as session:
        # Test plans
        result = await session.execute(select(Plan))
        plans = result.scalars().all()
        
        print(f"✅ Connected to database")
        print(f"📊 Found {len(plans)} plans:")
        for plan in plans:
            print(f"  - {plan.name}: ${plan.price_monthly}/mo")


if __name__ == "__main__":
    asyncio.run(test_connection())
```

Run:
```bash
python test_db.py
```

---

## Troubleshooting

### Connection Issues

**Error**: `connection refused`
- Check your DATABASE_URL is correct
- Verify Neon database is active
- Check network connectivity

**Error**: `SSL required`
- Ensure `sslmode=require` is in connection string

### Migration Issues

**Error**: `relation already exists`
```bash
# Reset migrations (WARNING: deletes data)
alembic downgrade base
alembic upgrade head
```

**Error**: `pgvector extension not found`
- Neon should have pgvector pre-installed
- Verify with: `SELECT * FROM pg_extension WHERE extname = 'vector';`

---

## Next Steps

After completing Sprint 1:

✅ Database schema is ready  
✅ All tables created  
✅ pgvector enabled  
✅ Backend connected  

**Ready for Sprint 2**:
- Authentication endpoints
- User registration/login
- Tenant creation
- JWT token management

---

## Success Criteria

Sprint 1 is complete when:

- [x] Neon database is configured
- [x] pgvector extension is enabled
- [x] All 10 tables are created
- [x] Migrations run successfully
- [x] Backend connects to database
- [x] Default plans are seeded
- [x] Vector index is created
- [ ] Test connection script passes
- [ ] All table relationships work

---

**Sprint Completed**: TBD  
**Next Sprint**: Sprint 2 - Authentication & Multi-tenancy
