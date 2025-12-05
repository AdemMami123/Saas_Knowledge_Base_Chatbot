# Sprint 1 Quick Setup Guide

Complete Sprint 1 database setup in 5 minutes.

## ✅ Prerequisites

- Python 3.11+ installed
- Neon account created
- Your Neon connection string ready

## 🚀 Step-by-Step Setup

### 1. Update Environment Variables

```bash
# Navigate to project root
cd saas_chatbot

# Update .env file
# Replace the DATABASE_URL with your Neon connection string
```

Your `.env` should have:
```env
DATABASE_URL=postgresql://neondb_owner:npg_beha82tqxmGD@ep-sweet-hat-ahtafwau-pooler.c-3.us-east-1.aws.neon.tech/neondb?sslmode=require

OPENAI_API_KEY=sk-your-key-here
```

### 2. Backend Setup

```powershell
cd backend

# Create virtual environment
python -m venv venv

# Activate
.\venv\Scripts\Activate.ps1

# Install dependencies (including pgvector)
pip install -r requirements/dev.txt
```

### 3. Run Database Migrations

This will create all tables in your Neon database:

```powershell
# Apply migrations
alembic upgrade head
```

**Expected Output**:
```
INFO  [alembic.runtime.migration] Running upgrade  -> 001, Initial Sprint 1 migration
```

### 4. Verify Database Setup

```powershell
# Run test script
python test_db.py
```

**Expected Output**:
```
🔍 Testing database connection...

✅ Database connected: PostgreSQL
   Version: PostgreSQL 16.x...

✅ pgvector extension is installed

📋 Checking tables:
   ✅ plans: 3 records
   ✅ users: 0 records
   ✅ tenants: 0 records
   ✅ memberships: 0 records
   ✅ documents: 0 records
   ✅ document_chunks: 0 records
   ✅ embeddings: 0 records
   ✅ conversations: 0 records
   ✅ messages: 0 records
   ✅ usage_events: 0 records

💰 Subscription Plans (3):
   - FREE:
     • Documents: 10
     • Storage: 100 MB
     • Messages/mo: 100
     • Members: 1
     • Price: $0.0/mo ($0.0/yr)
   - STARTER:
     • Documents: 100
     • Storage: 5000 MB
     • Messages/mo: 1000
     • Members: 5
     • Price: $29.0/mo ($290.0/yr)
   - PRO:
     • Documents: Unlimited
     • Storage: Unlimited MB
     • Messages/mo: Unlimited
     • Members: Unlimited
     • Price: $99.0/mo ($990.0/yr)

✅ All tests passed! Database is ready for Sprint 1.
```

### 5. Start Backend Server

```powershell
uvicorn app.main:app --reload --port 8000
```

**Verify**:
- Open http://localhost:8000 → Should show API info
- Open http://localhost:8000/docs → Swagger UI
- Open http://localhost:8000/health → `{"status": "healthy"}`

---

## 📊 What Was Created

### Database Tables (10)

1. **plans** - Subscription tiers (3 default plans)
2. **users** - User accounts
3. **tenants** - Workspaces/organizations
4. **memberships** - User-tenant relationships with roles
5. **documents** - Uploaded document metadata
6. **document_chunks** - Text chunks from documents
7. **embeddings** - Vector embeddings (pgvector)
8. **conversations** - Chat threads
9. **messages** - Chat messages
10. **usage_events** - Usage tracking for billing

### Extensions Enabled

- ✅ `uuid-ossp` - UUID generation
- ✅ `vector` - pgvector for embeddings

### Indexes Created

- User email index
- Tenant slug index
- Document status index
- **Vector similarity index** (IVFFlat)
- Conversation indexes
- Message indexes
- Usage event indexes

---

## 🔍 Verify Your Setup

### Check Neon Console

1. Go to [Neon Console](https://console.neon.tech)
2. Open your database
3. Check Tables tab → Should see 10 tables
4. Check Extensions → Should see `vector` enabled

### Query the Database

```sql
-- Connect via psql
psql 'your-neon-connection-string'

-- List tables
\dt

-- Check plans
SELECT name, max_documents, price_monthly FROM plans;

-- Check vector extension
SELECT * FROM pg_extension WHERE extname = 'vector';

-- Check embeddings table structure
\d embeddings
```

---

## 🎯 Sprint 1 Complete!

You now have:

- ✅ Neon PostgreSQL database configured
- ✅ pgvector extension enabled
- ✅ All 10 tables created
- ✅ 3 subscription plans seeded
- ✅ Vector similarity search ready
- ✅ Backend connected and running

---

## 🐛 Troubleshooting

### Connection Error

**Issue**: `could not connect to server`

**Solution**:
- Verify your DATABASE_URL is correct
- Check Neon database is not suspended (free tier auto-suspends)
- Test connection: `psql 'your-connection-string'`

### Migration Error

**Issue**: `relation already exists`

**Solution**:
```powershell
# Rollback and reapply
alembic downgrade base
alembic upgrade head
```

### pgvector Not Found

**Issue**: `type "vector" does not exist`

**Solution**:
Neon should have pgvector by default. If not:
```sql
CREATE EXTENSION vector;
```

### Import Errors

**Issue**: `No module named 'pgvector'`

**Solution**:
```powershell
pip install pgvector
```

---

## 📝 Next Steps

**Sprint 2**: Authentication & Multi-tenancy

Will implement:
- User registration/login endpoints
- JWT authentication
- Tenant creation
- Role-based access control
- Protected API routes

See `docs/sprints/sprint-planning.md` for details.

---

## 🔗 Resources

- [Sprint 1 Documentation](../docs/sprints/sprint-1-database.md)
- [Database Schema](../docs/database/schema.md)
- [Neon Documentation](https://neon.tech/docs)
- [pgvector Documentation](https://github.com/pgvector/pgvector)

---

**Sprint 1 Status**: ✅ COMPLETE  
**Time to Complete**: ~10 minutes  
**Ready for**: Sprint 2 - Authentication
