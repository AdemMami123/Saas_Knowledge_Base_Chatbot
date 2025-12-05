# Backend Quick Reference

## 🚀 Start Server
```powershell
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

## 🧪 Run Tests
```powershell
.\quick_test.ps1
```

## 🌐 URLs
- Server: http://127.0.0.1:8000
- API Docs: http://127.0.0.1:8000/docs
- Alternative Docs: http://127.0.0.1:8000/redoc
- Health: http://127.0.0.1:8000/health

## 📋 Required Environment Variables
```env
DATABASE_URL=postgresql+asyncpg://user:pass@host/db
API_SECRET_KEY=your-32-char-secret-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
BACKEND_CORS_ORIGINS=["http://localhost:3000"]
```

## 🔐 Authentication Endpoints

### Register
```powershell
$data = @{
    email = "user@example.com"
    password = "SecurePass123!"
    full_name = "John Doe"
} | ConvertTo-Json

Invoke-WebRequest -Method Post `
    -Uri "http://127.0.0.1:8000/api/auth/register" `
    -ContentType "application/json" `
    -Body $data `
    -SessionVariable session
```

### Login
```powershell
$data = @{
    email = "user@example.com"
    password = "SecurePass123!"
} | ConvertTo-Json

Invoke-WebRequest -Method Post `
    -Uri "http://127.0.0.1:8000/api/auth/login" `
    -ContentType "application/json" `
    -Body $data `
    -SessionVariable session
```

### Get Current User
```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/auth/me" `
    -WebSession $session
```

### Logout
```powershell
Invoke-WebRequest -Method Post `
    -Uri "http://127.0.0.1:8000/api/auth/logout" `
    -WebSession $session
```

## 🏢 Tenant Endpoints

### List Tenants
```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/tenants" `
    -WebSession $session
```

### Create Tenant
```powershell
$data = @{
    name = "My Company"
    slug = "my-company"
} | ConvertTo-Json

Invoke-WebRequest -Method Post `
    -Uri "http://127.0.0.1:8000/api/tenants" `
    -ContentType "application/json" `
    -Body $data `
    -WebSession $session
```

### Get Current Tenant
```powershell
$headers = @{ "X-Tenant-ID" = "tenant-id-here" }
Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/tenants/current" `
    -Headers $headers `
    -WebSession $session
```

## 🔧 Common Commands

### Generate Secret Key
```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### Kill Process on Port 8000
```powershell
netstat -ano | findstr :8000
taskkill /F /PID <process-id>
```

### Test Database Connection
```powershell
python -c "from app.core.database import get_db; print('OK')"
```

### Check Configuration
```powershell
python -c "from app.core.config import settings; print(settings.PROJECT_NAME)"
```

## 📁 Key Files
- `.env` - Your configuration
- `.env.example` - Template
- `quick_test.ps1` - Automated tests
- `SPRINT2_COMPLETE.md` - Full docs
- `SPRINT2_REVIEW.md` - Review summary

## 🐛 Troubleshooting

### Port in Use
```powershell
netstat -ano | findstr :8000
taskkill /F /PID <pid>
```

### Database Error
- Check DATABASE_URL in .env
- Verify using postgresql+asyncpg:// scheme
- Test: `psql <database-url>`

### CORS Error
- Add frontend URL to BACKEND_CORS_ORIGINS
- Format: ["http://localhost:3000"]
- Restart server

### 401 Unauthorized
- Check JWT cookie present
- Token may be expired (24h default)
- Verify API_SECRET_KEY unchanged

### 403 Forbidden
- User lacks required role
- Check tenant membership
- Verify X-Tenant-ID header

## 💡 Tips
- Use `--reload` for development
- Check `/docs` for interactive API testing
- Run `quick_test.ps1` after changes
- Sessions auto-manage cookies
- Tokens expire after 24 hours
- Default role on tenant creation: OWNER

## 📖 More Info
See [SPRINT2_COMPLETE.md](./SPRINT2_COMPLETE.md) for detailed documentation.
