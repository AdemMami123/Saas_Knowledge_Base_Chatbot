# Infrastructure

Docker Compose configuration for local development environment.

## Services

- **PostgreSQL** (port 5432) - Database with pgvector extension
- **Redis** (port 6379) - Caching and job queue
- **MinIO** (port 9000, 9001) - S3-compatible object storage

## Quick Start

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop all services
docker-compose down

# Stop and remove volumes (WARNING: deletes all data)
docker-compose down -v
```

## Service Details

### PostgreSQL
- User: `postgres`
- Password: `postgres`
- Database: `saas_chatbot_dev`
- Extensions: `pgvector`, `uuid-ossp`

### Redis
- No authentication (local dev only)
- Persistence enabled

### MinIO
- Root user: `minioadmin`
- Root password: `minioadmin`
- Console: http://localhost:9001
- API: http://localhost:9000
- Default bucket: `documents`

## Deployment Configs

Production deployment configurations will be added in Sprint 6:
- Railway/Render deployment
- Vercel config for frontend
- Neon database connection
- Environment-specific settings
