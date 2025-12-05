# Database Schema

## Entity Relationship Diagram (ERD)

```
┌─────────────┐
│    User     │
├─────────────┤
│ id (PK)     │◄────────┐
│ email       │         │
│ password    │         │
│ full_name   │         │
│ is_active   │         │
│ created_at  │         │
└─────────────┘         │
                        │
                        │ user_id
                        │
              ┌─────────┴────────┐
              │  TenantMember    │
              ├──────────────────┤
              │ id (PK)          │
              │ user_id (FK)     │
              │ tenant_id (FK)   │──────┐
              │ role             │      │
              │ created_at       │      │
              └──────────────────┘      │
                                        │ tenant_id
                                        │
┌─────────────┐                         │
│   Tenant    │◄────────────────────────┘
├─────────────┤
│ id (PK)     │◄────────────────────────┐
│ name        │                         │
│ slug        │                         │
│ plan        │                         │
│ is_active   │                         │
│ created_at  │                         │
└─────────────┘                         │
                                        │ tenant_id
                                        │
              ┌─────────────────────────┤
              │                         │
    ┌─────────┴────────┐     ┌─────────┴────────┐
    │    Document      │     │   ChatSession    │
    ├──────────────────┤     ├──────────────────┤
    │ id (PK)          │     │ id (PK)          │
    │ tenant_id (FK)   │     │ tenant_id (FK)   │
    │ name             │     │ user_id (FK)     │
    │ file_type        │     │ title            │
    │ s3_key           │     │ created_at       │
    │ status           │     └──────────────────┘
    │ chunk_count      │              │
    │ uploaded_by (FK) │              │ session_id
    │ created_at       │              │
    └──────────────────┘              │
             │                        │
             │ document_id            │
             │                        ▼
             │              ┌──────────────────┐
             │              │   ChatMessage    │
             │              ├──────────────────┤
             │              │ id (PK)          │
             │              │ session_id (FK)  │
             │              │ role             │
             │              │ content          │
             │              │ sources (JSON)   │
             │              │ created_at       │
             │              └──────────────────┘
             │
             ▼
    ┌──────────────────┐
    │  DocumentChunk   │
    ├──────────────────┤
    │ id (PK)          │
    │ document_id (FK) │
    │ content          │
    │ embedding (vec)  │  ← pgvector column
    │ metadata (JSON)  │
    │ chunk_index      │
    │ created_at       │
    └──────────────────┘
```

## Table Details

### users
Stores user account information.

| Column          | Type      | Description                    |
|-----------------|-----------|--------------------------------|
| id              | UUID      | Primary key                    |
| email           | VARCHAR   | Unique email address           |
| hashed_password | VARCHAR   | Bcrypt hashed password         |
| full_name       | VARCHAR   | User's full name               |
| is_active       | BOOLEAN   | Account active status          |
| created_at      | TIMESTAMP | Account creation time          |
| updated_at      | TIMESTAMP | Last update time               |

**Indexes:**
- PRIMARY KEY (id)
- UNIQUE INDEX (email)

---

### tenants
Represents workspaces/organizations.

| Column     | Type      | Description                       |
|------------|-----------|-----------------------------------|
| id         | UUID      | Primary key                       |
| name       | VARCHAR   | Workspace name                    |
| slug       | VARCHAR   | URL-friendly identifier           |
| plan       | VARCHAR   | Subscription plan (free/starter/pro) |
| is_active  | BOOLEAN   | Workspace active status           |
| created_at | TIMESTAMP | Creation time                     |
| updated_at | TIMESTAMP | Last update time                  |

**Indexes:**
- PRIMARY KEY (id)
- UNIQUE INDEX (slug)

---

### tenant_members
Many-to-many relationship between users and tenants with roles.

| Column     | Type      | Description                            |
|------------|-----------|----------------------------------------|
| id         | UUID      | Primary key                            |
| user_id    | UUID      | Foreign key → users.id                 |
| tenant_id  | UUID      | Foreign key → tenants.id               |
| role       | ENUM      | Role: owner, admin, member, viewer     |
| created_at | TIMESTAMP | Membership start time                  |

**Indexes:**
- PRIMARY KEY (id)
- FOREIGN KEY (user_id) → users(id)
- FOREIGN KEY (tenant_id) → tenants(id)
- UNIQUE INDEX (user_id, tenant_id)

---

### documents
Metadata for uploaded documents.

| Column       | Type      | Description                          |
|--------------|-----------|--------------------------------------|
| id           | UUID      | Primary key                          |
| tenant_id    | UUID      | Foreign key → tenants.id             |
| name         | VARCHAR   | Original filename                    |
| file_type    | VARCHAR   | File extension (pdf, docx, txt, url) |
| file_size    | INTEGER   | Size in bytes                        |
| s3_key       | VARCHAR   | S3 object key                        |
| url          | VARCHAR   | Source URL (for URL documents)       |
| status       | ENUM      | pending, processing, completed, failed |
| error_message| TEXT      | Error details if failed              |
| chunk_count  | INTEGER   | Number of chunks created             |
| uploaded_by  | UUID      | Foreign key → users.id               |
| created_at   | TIMESTAMP | Upload time                          |
| updated_at   | TIMESTAMP | Last update time                     |

**Indexes:**
- PRIMARY KEY (id)
- FOREIGN KEY (tenant_id) → tenants(id)
- FOREIGN KEY (uploaded_by) → users(id)
- INDEX (tenant_id, status)

---

### document_chunks
Text chunks with vector embeddings for RAG.

| Column      | Type      | Description                          |
|-------------|-----------|--------------------------------------|
| id          | UUID      | Primary key                          |
| document_id | UUID      | Foreign key → documents.id           |
| content     | TEXT      | Text content of chunk                |
| embedding   | VECTOR(1536) | Vector embedding (pgvector)       |
| metadata    | JSONB     | Additional metadata (page, section)  |
| chunk_index | INTEGER   | Sequential chunk number              |
| created_at  | TIMESTAMP | Creation time                        |

**Indexes:**
- PRIMARY KEY (id)
- FOREIGN KEY (document_id) → documents(id)
- INDEX (document_id)
- VECTOR INDEX (embedding) USING ivfflat  ← pgvector index

**Note**: Vector dimension (1536) matches OpenAI's text-embedding-3-small model.

---

### chat_sessions
Conversation threads.

| Column     | Type      | Description                     |
|------------|-----------|---------------------------------|
| id         | UUID      | Primary key                     |
| tenant_id  | UUID      | Foreign key → tenants.id        |
| user_id    | UUID      | Foreign key → users.id          |
| title      | VARCHAR   | Session title (auto-generated)  |
| created_at | TIMESTAMP | Session start time              |
| updated_at | TIMESTAMP | Last message time               |

**Indexes:**
- PRIMARY KEY (id)
- FOREIGN KEY (tenant_id) → tenants(id)
- FOREIGN KEY (user_id) → users(id)
- INDEX (tenant_id, user_id)

---

### chat_messages
Individual messages within a session.

| Column     | Type      | Description                          |
|------------|-----------|--------------------------------------|
| id         | UUID      | Primary key                          |
| session_id | UUID      | Foreign key → chat_sessions.id       |
| role       | VARCHAR   | Message role (user, assistant, system) |
| content    | TEXT      | Message content                      |
| sources    | JSONB     | Array of source document IDs         |
| created_at | TIMESTAMP | Message time                         |

**Indexes:**
- PRIMARY KEY (id)
- FOREIGN KEY (session_id) → chat_sessions(id)
- INDEX (session_id, created_at)

---

## Migrations

Migrations are managed with Alembic:

```bash
# Create migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

### Migration Sequence

1. **001_initial.py** - Users, Tenants, TenantMembers
2. **002_documents.py** - Documents, DocumentChunks (Sprint 2)
3. **003_chat.py** - ChatSessions, ChatMessages (Sprint 3)
4. **004_pgvector.py** - Add vector column and indexes (Sprint 3)

---

## pgvector Configuration

Enable pgvector extension:
```sql
CREATE EXTENSION vector;
```

Create vector index for fast similarity search:
```sql
CREATE INDEX ON document_chunks 
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);
```

Query similar vectors:
```sql
SELECT id, content, 1 - (embedding <=> query_embedding) AS similarity
FROM document_chunks
WHERE document_id IN (tenant_document_ids)
ORDER BY embedding <=> query_embedding
LIMIT 10;
```

---

## Data Retention & Privacy

- **Soft Deletes**: Important records use `is_active` flag
- **Hard Deletes**: Document chunks cascade delete with parent document
- **GDPR**: User data can be fully purged on request
- **Tenant Isolation**: All queries filtered by tenant_id
