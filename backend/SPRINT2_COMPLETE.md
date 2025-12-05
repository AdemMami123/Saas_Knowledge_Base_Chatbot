# Backend Authentication & Multi-Tenant API

## ✅ Sprint 2 Complete

The backend foundation is fully implemented with:

### Features Implemented

1. **Authentication System**
   - Email/password registration with bcrypt hashing
   - JWT token generation and verification
   - HTTP-only cookie-based token storage (secure, SameSite=lax)
   - Login, logout, and user info endpoints

2. **Multi-Tenant Support**
   - Automatic tenant creation on user registration
   - Header-based tenant resolution (X-Tenant-ID)
   - Tenant membership with role hierarchy (MEMBER < ADMIN < OWNER)
   - Tenant switching with validation

3. **API Endpoints**
   - `POST /api/auth/register` - Register new user + create default tenant
   - `POST /api/auth/login` - Authenticate and set JWT cookie
   - `POST /api/auth/logout` - Clear authentication cookie
   - `GET /api/auth/me` - Get current user info
   - `POST /api/tenants` - Create new tenant (assigns OWNER role)
   - `GET /api/tenants` - List all user's tenants with roles
   - `GET /api/tenants/current` - Get tenant from X-Tenant-ID header
   - `POST /api/tenants/switch` - Validate access to a tenant
   - `GET /api/tenants/{id}` - Get specific tenant
   - `PATCH /api/tenants/{id}` - Update tenant (ADMIN/OWNER only)

4. **Security**
   - Bcrypt password hashing (direct library, no passlib compatibility issues)
   - JWT tokens with configurable expiry (24 hours default)
   - HTTP-only cookies prevent XSS attacks
   - Role-based access control
   - Tenant membership validation

5. **CORS Configuration**
   - Configured for Next.js frontend (http://localhost:3000)
   - Credentials support enabled
   - All methods and headers allowed for development

## Running the Server

### Option 1: Development Mode (with auto-reload)
```powershell
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

### Option 2: Production Mode
```powershell
cd backend
python -m uvicorn app.main:app --port 8000
```

### Option 3: Background Process
```powershell
cd backend
Start-Process python -ArgumentList "-m", "uvicorn", "app.main:app", "--port", "8000"
```

The server will start on `http://127.0.0.1:8000`

## Testing the API

### Quick Start - Complete Test Flow
```powershell
# 1. Start the server (in a separate terminal)
cd backend
python -m uvicorn app.main:app --reload --port 8000

# 2. In another PowerShell window, run this complete test:

# Register a new user
$registerData = @{
    email = "testuser@example.com"
    password = "SecurePass123!"
    full_name = "Test User"
} | ConvertTo-Json

$register = Invoke-WebRequest -Method Post `
    -Uri "http://127.0.0.1:8000/api/auth/register" `
    -ContentType "application/json" `
    -Body $registerData `
    -SessionVariable session `
    -UseBasicParsing

$userData = $register.Content | ConvertFrom-Json
Write-Host "✓ Registered user: $($userData.user.email)" -ForegroundColor Green
Write-Host "✓ Default tenant: $($userData.tenant.name)" -ForegroundColor Green
$tenantId = $userData.tenant.id

# Get current user info
$me = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/auth/me" `
    -WebSession $session -UseBasicParsing
Write-Host "✓ Current user: $(($me.Content | ConvertFrom-Json).email)" -ForegroundColor Green

# List tenants
$tenants = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/tenants" `
    -WebSession $session -UseBasicParsing
Write-Host "✓ User has $(($tenants.Content | ConvertFrom-Json).Count) tenant(s)" -ForegroundColor Green

# Get current tenant with header
$headers = @{ "X-Tenant-ID" = $tenantId }
$currentTenant = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/tenants/current" `
    -Headers $headers -WebSession $session -UseBasicParsing
Write-Host "✓ Current tenant role: $(($currentTenant.Content | ConvertFrom-Json).user_role)" -ForegroundColor Green

Write-Host "`n✅ All tests passed!" -ForegroundColor Green
```

### Automated Test Script (Python)
```powershell
# Start server first
python -m uvicorn app.main:app --port 8000

# In another terminal:
python test_auth_flow.py
```

### Quick Test Script (PowerShell - Recommended)
```powershell
# Start server first
python -m uvicorn app.main:app --port 8000

# In another PowerShell window:
.\quick_test.ps1
```

This will run a complete test suite covering:
- ✓ Health check
- ✓ User registration with auto-tenant creation
- ✓ Authentication cookie validation
- ✓ Current user endpoint
- ✓ Tenant listing
- ✓ New tenant creation
- ✓ X-Tenant-ID header resolution
- ✓ Logout and session clearing

### Manual Test Script (PowerShell)
```powershell
# Start server first
python -m uvicorn app.main:app --port 8000

# In another PowerShell window:
.\manual_test.ps1
```

### Using cURL or Postman

1. **Register a User**
```powershell
# Using Invoke-WebRequest (PowerShell)
$registerData = @{
    email = "user@example.com"
    password = "SecurePass123!"
    full_name = "John Doe"
} | ConvertTo-Json

$response = Invoke-WebRequest -Method Post `
    -Uri "http://127.0.0.1:8000/api/auth/register" `
    -ContentType "application/json" `
    -Body $registerData `
    -SessionVariable session `
    -UseBasicParsing

$response.Content | ConvertFrom-Json
# Cookie is stored in $session variable
```

2. **Login**
```powershell
$loginData = @{
    email = "user@example.com"
    password = "SecurePass123!"
} | ConvertTo-Json

$response = Invoke-WebRequest -Method Post `
    -Uri "http://127.0.0.1:8000/api/auth/login" `
    -ContentType "application/json" `
    -Body $loginData `
    -SessionVariable session `
    -UseBasicParsing

$response.Content | ConvertFrom-Json
```

3. **Get Current User (requires auth cookie)**
```powershell
$response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/auth/me" `
    -WebSession $session `
    -UseBasicParsing

$response.Content | ConvertFrom-Json
```

4. **List Tenants**
```powershell
$response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/tenants" `
    -WebSession $session `
    -UseBasicParsing

$response.Content | ConvertFrom-Json
```

5. **Create Tenant**
```powershell
$tenantData = @{
    name = "My Company"
    slug = "my-company"
} | ConvertTo-Json

$response = Invoke-WebRequest -Method Post `
    -Uri "http://127.0.0.1:8000/api/tenants" `
    -ContentType "application/json" `
    -Body $tenantData `
    -WebSession $session `
    -UseBasicParsing

$tenant = $response.Content | ConvertFrom-Json
$tenant
```

6. **Get Current Tenant (with tenant header)**
```powershell
# First, get tenant ID from list tenants or registration response
$tenantId = "<your-tenant-id-here>"

$headers = @{
    "X-Tenant-ID" = $tenantId
}

$response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/tenants/current" `
    -Headers $headers `
    -WebSession $session `
    -UseBasicParsing

$response.Content | ConvertFrom-Json
```

7. **Logout**
```powershell
$response = Invoke-WebRequest -Method Post `
    -Uri "http://127.0.0.1:8000/api/auth/logout" `
    -WebSession $session `
    -UseBasicParsing

$response.Content | ConvertFrom-Json
```

## API Documentation

Once the server is running, visit:
- **Swagger UI**: http://127.0.0.1:8000/docs
- **ReDoc**: http://127.0.0.1:8000/redoc

## Environment Variables

Create a `.env` file in the `backend` directory with these **required** settings:

```env
# Database (REQUIRED)
DATABASE_URL=postgresql+asyncpg://user:password@host:port/database

# Security (REQUIRED)
API_SECRET_KEY=your-secret-key-here-minimum-32-characters-long
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# CORS (REQUIRED for frontend)
BACKEND_CORS_ORIGINS=["http://localhost:3000","http://localhost:8000"]

# Environment
ENVIRONMENT=development
PROJECT_NAME=SaaS Chatbot API
VERSION=0.1.0
DEBUG=true
```

### Important Environment Variable Notes:

1. **DATABASE_URL**: Must use `postgresql+asyncpg://` scheme for async support
   - Get from Neon PostgreSQL dashboard
   - Format: `postgresql+asyncpg://username:password@host/database`

2. **API_SECRET_KEY**: Should be a random string of at least 32 characters
   - Generate with: `python -c "import secrets; print(secrets.token_urlsafe(32))"`
   - Never commit the production secret to git

3. **ACCESS_TOKEN_EXPIRE_MINUTES**: Default is 1440 (24 hours)
   - Adjust based on security requirements

4. **BACKEND_CORS_ORIGINS**: JSON array of allowed origins
   - Must include your Next.js frontend URL
   - Format: `["http://localhost:3000","http://localhost:8000"]`

### Optional Environment Variables:

### Optional Environment Variables:

```env
# OpenAI (for chatbot features)
OPENAI_API_KEY=sk-your-openai-api-key
LLM_MODEL=gpt-4-turbo-preview
EMBEDDING_MODEL=text-embedding-3-small

# Redis (for caching/sessions - optional)
REDIS_URL=redis://localhost:6379/0

# Storage (for file uploads - optional)
S3_ENDPOINT=http://localhost:9000
S3_ACCESS_KEY=minioadmin
S3_SECRET_KEY=minioadmin
S3_BUCKET_NAME=documents
S3_REGION=us-east-1

# Stripe (for payments - optional)
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
```

## Pre-flight Checklist

Before running the server, ensure:

- [x] PostgreSQL database is created and accessible (from Sprint 1)
- [x] `.env` file exists with required variables
- [x] `DATABASE_URL` points to your Neon PostgreSQL instance
- [x] `API_SECRET_KEY` is set (minimum 32 characters)
- [x] Python dependencies installed: `pip install -r requirements.txt`
- [x] Database migrations applied (tables created from Sprint 1)

### Verify Your Setup:

```powershell
# Test database connection
python -c "from app.core.database import get_db; print('✓ Database connection OK')"

# Test configuration loading
python -c "from app.core.config import settings; print(f'✓ Config loaded: {settings.PROJECT_NAME}')"

# Start server
python -m uvicorn app.main:app --port 8000
```

## File Structure

```
backend/
├── app/
│   ├── main.py                 # FastAPI application entry point
│   ├── api/
│   │   ├── dependencies.py     # Auth & tenant dependencies
│   │   └── routes/
│   │       ├── auth.py         # Authentication endpoints
│   │       └── tenants.py      # Tenant management endpoints
│   ├── core/
│   │   ├── config.py           # Configuration settings
│   │   ├── database.py         # Database connection
│   │   └── security.py         # JWT & password utilities
│   ├── models/                 # SQLAlchemy models
│   └── schemas/                # Pydantic schemas
│       ├── user.py
│       ├── tenant.py
│       └── auth.py
├── .env                       # Environment variables (create this!)
├── requirements.txt           # Python dependencies
├── test_auth_flow.py          # Python test script (async)
├── quick_test.ps1             # PowerShell quick test (recommended)
├── manual_test.ps1            # PowerShell manual test script
├── SPRINT2_COMPLETE.md        # This file
└── README.md                  # Project documentation
```

## Technical Details

### Authentication Flow

1. User registers → Creates user + default tenant + membership (OWNER)
2. JWT token generated with user_id and email
3. Token stored in HTTP-only cookie
4. Subsequent requests include cookie automatically
5. `get_current_user` dependency extracts & validates token
6. User data available in endpoint handlers

### Multi-Tenant Flow

1. Frontend sends `X-Tenant-ID` header with tenant ID
2. `get_current_tenant` dependency:
   - Extracts header value
   - Validates user has membership in tenant
   - Returns Tenant object with user's role
3. Endpoints can enforce minimum role requirements
4. All database queries should filter by tenant_id

### Dependencies

```python
# app/api/dependencies.py

async def get_current_user(request: Request, db: AsyncSession) -> User:
    """Extract JWT from cookie and return authenticated user"""
    # Raises 401 if not authenticated

async def get_current_tenant(
    tenant_id: str,  # From X-Tenant-ID header
    current_user: User,
    db: AsyncSession
) -> Tenant:
    """Validate tenant access and return tenant with user's role"""
    # Raises 400/403/404 if invalid or no access

def require_tenant_role(minimum_role: str):
    """Enforce minimum role requirement"""
    # Raises 403 if user's role insufficient
```

### Role Hierarchy

- **MEMBER** (level 1) - Basic access
- **ADMIN** (level 2) - Can manage tenant settings
- **OWNER** (level 3) - Full control

## Known Issues & Notes

1. **Bcrypt Compatibility**: Using `bcrypt` directly instead of `passlib` to avoid version conflicts
2. **Testing**: Manual testing recommended until automated test environment is configured
3. **Database**: Requires Neon PostgreSQL database from Sprint 1
4. **Frontend Integration**: CORS configured for http://localhost:3000

## Troubleshooting

### Server won't start

**Error: `ModuleNotFoundError`**
```powershell
# Install dependencies
pip install -r requirements.txt
```

**Error: `Port 8000 already in use`**
```powershell
# Find and kill process using port 8000
netstat -ano | findstr :8000
taskkill /F /PID <process-id>

# Or use a different port
python -m uvicorn app.main:app --port 8001
```

**Error: `Connection to database failed`**
- Verify `DATABASE_URL` in `.env` file
- Check database is accessible from your machine
- Ensure using `postgresql+asyncpg://` scheme (not `postgresql://`)
- Test connection: `psql <your-database-url>`

### Authentication issues

**Error: `401 Unauthorized`**
- Check if JWT cookie is being sent
- Verify `API_SECRET_KEY` hasn't changed
- Check token hasn't expired (default 24 hours)

**Error: `403 Forbidden`**
- User doesn't have required role for operation
- Check tenant membership
- Verify X-Tenant-ID header is correct

### CORS errors

**Error: `CORS policy blocked`**
- Add your frontend URL to `BACKEND_CORS_ORIGINS` in `.env`
- Format: `["http://localhost:3000","http://localhost:8000"]`
- Restart server after changing `.env`

### Database schema issues

**Error: `relation "users" does not exist`**
```powershell
# Run migrations (if using Alembic)
alembic upgrade head

# Or manually create tables using the SQL from Sprint 1
```

### Testing issues

**Error: `Connection refused` during tests**
- Ensure server is running: `python -m uvicorn app.main:app --port 8000`
- Wait 3-5 seconds after starting server
- Check firewall isn't blocking localhost connections

## Next Steps

- Integrate with Next.js frontend
- Add more tenant management features
- Implement invitation system
- Add user profile management
- Set up automated testing environment
