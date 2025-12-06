# RAG Chat System - Frontend Integration Guide

This guide explains how to run the integrated RAG chat system with both backend and frontend.

## Prerequisites

- Node.js 18+ (for frontend)
- Python 3.9+ (for backend)
- PostgreSQL 13+ with pgvector extension
- All environment variables configured (see below)

## System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend (Next.js)                   │
│  - Chat UI (messages, input, controls)                  │
│  - Conversation management sidebar                      │
│  - Real-time streaming with SSE                         │
│  - Export/Delete functionality                          │
└─────────────────────┬───────────────────────────────────┘
                      │ HTTP/REST
                      │ WebSocket (SSE)
                      ▼
┌─────────────────────────────────────────────────────────┐
│               Backend (FastAPI/Python)                  │
│  - RAG Service with Gemini AI                           │
│  - Hybrid search (vector + keyword)                     │
│  - Streaming responses                                  │
│  - Conversation persistence (PostgreSQL)                │
│  - Multi-tenant isolation                               │
└─────────────────────┬───────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────┐
│           Data Layer (PostgreSQL + PGVector)            │
│  - User/Tenant management                               │
│  - Conversations & Messages                             │
│  - Documents & Chunks                                   │
│  - Vector embeddings                                    │
└─────────────────────────────────────────────────────────┘
```

## Setup Instructions

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/Scripts/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements/base.txt

# Configure environment
# Edit .env and set:
# - DATABASE_URL=postgresql://user:password@localhost/saas_chatbot_dev
# - GOOGLE_API_KEY=your_gemini_api_key
# - OPENAI_API_KEY=your_openai_api_key (optional, for embeddings)

# Run migrations (if needed)
# python -m alembic upgrade head

# Start server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Configure environment (.env.local)
# These should match the backend configuration:
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=your-secret-key-min-32-chars

# Start development server
npm run dev
```

The frontend will be available at: `http://localhost:3000`

## Environment Configuration

### Backend (.env)

```env
# Database
DATABASE_URL=postgresql://postgres:password@localhost:5432/saas_chatbot_dev

# AI Models
GOOGLE_API_KEY=your_gemini_api_key
LLM_MODEL=gemini-2.0-flash-001
OPENAI_API_KEY=your_openai_api_key  # Optional for embeddings

# Security
API_SECRET_KEY=change-this-in-production-make-it-32-chars-min
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# CORS
BACKEND_CORS_ORIGINS=["http://localhost:3000","http://127.0.0.1:3000"]

# Environment
ENVIRONMENT=development
DEBUG=True
LOG_LEVEL=info
```

### Frontend (.env.local)

```env
# API
NEXT_PUBLIC_API_URL=http://localhost:8000

# Auth
NEXTAUTH_URL=http://localhost:3000
NEXTAUTH_SECRET=your-nextauth-secret-key-change-in-production-min-32-chars

# App
NEXT_PUBLIC_APP_NAME=SaaS Chatbot
NEXT_PUBLIC_APP_URL=http://localhost:3000
```

## Using the Chat System

### 1. Access the Chat

Navigate to: `http://localhost:3000/dashboard/chat`

### 2. Chat Features

**Basic Chat:**
- Type a question in the input field
- Press Enter or click "Send"
- Responses appear with source documents

**Streaming Chat:**
- Click "Stream" button instead of "Send"
- See real-time token generation
- Better UX with immediate feedback

**Document Filtering:**
- Upload documents first via the Documents page
- Select documents to search within them
- Backend automatically filters results

**Conversation Management:**
- Left sidebar shows all conversations
- Click to open any conversation
- Search conversations by title/content
- Delete conversations with trash icon
- Export as Markdown/JSON/Text

### 3. Conversation Structure

Each conversation includes:
- **User Message**: What the user asked
- **Assistant Response**: AI-generated answer
- **Sources**: Relevant documents with chunks
- **Timestamps**: Creation/update times

### 4. Multi-Turn Conversations

- Ask initial question
- Follow-up questions maintain context
- System uses conversation history for better answers
- Titles auto-generate after first message

## API Endpoints

### Chat Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/chat` | POST | Send chat message with RAG |
| `/api/chat/stream` | POST | Stream response in real-time |
| `/api/chat/conversations` | GET | List all conversations |
| `/api/chat/conversations/{id}` | GET | Get single conversation |
| `/api/chat/conversations/{id}` | DELETE | Delete conversation |
| `/api/chat/conversations/search` | GET | Search conversations |
| `/api/chat/conversations/{id}/generate-title` | POST | Auto-generate title |
| `/api/chat/conversations/{id}/export` | GET | Export conversation |
| `/api/chat/usage` | GET | Get usage statistics |

### Authentication

All endpoints require Bearer token authentication:

```javascript
headers: {
  'Authorization': 'Bearer YOUR_ACCESS_TOKEN',
  'Content-Type': 'application/json'
}
```

Token is stored in `localStorage.access_token` after login.

## Frontend Components

### ChatPage.tsx
- Main chat interface
- Message display with streaming
- Input handling
- Export/Delete controls

### ConversationList.tsx
- Sidebar with conversation history
- Search functionality
- Quick delete/export buttons
- Collapsible sidebar

### ChatLayout.tsx
- Layout wrapper combining chat + sidebar
- Route navigation
- State management

## Frontend Hooks

### useChat()

Provides RAG operations:

```typescript
const {
  isLoading,      // true while sending message
  isStreaming,    // true while streaming response
  sendMessage,    // Send message and get response
  streamMessage,  // Stream response in real-time
  getConversations,
  searchConversations,
  deleteConversation,
  exportConversation,
} = useChat()
```

## Testing the System

### 1. Manual Testing

```bash
# Terminal 1: Start backend
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# Terminal 2: Start frontend
cd frontend
npm run dev

# Terminal 3: Optional - Run tests
cd backend
python test_rag_complete.py
```

### 2. Test Scenarios

1. **New Conversation**
   - Open chat page
   - Ask a question
   - Verify response and sources

2. **Multi-turn**
   - Ask initial question
   - Ask follow-up without context
   - Verify system understands

3. **Streaming**
   - Use "Stream" button
   - Watch tokens appear in real-time
   - Verify sources appear at end

4. **Export**
   - Open conversation
   - Click export icon
   - Download Markdown file
   - Verify content

5. **Search**
   - Type in search box
   - Verify matching conversations appear
   - Click to open result

### 3. Automated Testing

```bash
cd backend
# Run RAG system tests
python test_rag_complete.py

# Run with httpx
pip install httpx
python -c "
import asyncio
from test_rag_complete import RAGTestSuite

async def main():
    tester = RAGTestSuite()
    await tester.run_all()

asyncio.run(main())
"
```

## Troubleshooting

### Frontend Issues

**"Cannot GET /api/chat"**
- Backend not running on port 8000
- Check `NEXT_PUBLIC_API_URL` in `.env.local`
- Verify CORS configuration in backend

**"Unauthorized" (401)**
- Token expired, re-login
- Check localStorage for access_token
- Verify token in Authorization header

**Messages not appearing**
- Check browser console for errors
- Verify API response in Network tab
- Check backend logs for errors

### Backend Issues

**"Connection refused" on database**
- PostgreSQL not running
- Check DATABASE_URL in .env
- Verify pgvector extension installed:
  ```sql
  CREATE EXTENSION IF NOT EXISTS vector;
  ```

**"No API key provided"**
- GOOGLE_API_KEY not set in .env
- Get key from Google AI Studio
- Restart backend after setting

**"ModuleNotFoundError"**
- Dependencies not installed
- Run: `pip install -r requirements/base.txt`
- Verify Python version 3.9+

### Streaming Issues

**Stream closes immediately**
- Check Network tab for response code
- Verify API endpoint returns 200
- Check for proxy/firewall blocking SSE

**Tokens not appearing**
- Verify fetch response readable
- Check decoder implementation
- Verify NEXT_PUBLIC_API_URL is correct

## Performance Optimization

### Frontend

```typescript
// Memoize components to prevent re-renders
import { memo } from 'react'
const ChatMessage = memo(({ message }) => ...)

// Use virtual scrolling for long conversations
import { FixedSizeList } from 'react-window'

// Lazy load images/heavy content
import dynamic from 'next/dynamic'
const HeavyComponent = dynamic(() => import('./Heavy'))
```

### Backend

```python
# Enable query caching
from functools import lru_cache

@lru_cache(maxsize=100)
def get_cached_results(query_hash):
    pass

# Create database indexes
CREATE INDEX idx_chunks_embedding ON document_chunks 
USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

# Connection pooling
engine = create_async_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True
)
```

## Production Deployment

### Frontend (Vercel, Netlify, or Self-hosted)

```bash
# Build
npm run build

# Test production build locally
npm run start

# Deploy
# Vercel: git push (auto-deploys)
# Netlify: connect GitHub repo
# Self-hosted: upload 'out' or 'build' folder
```

### Backend (Docker, AWS, or Self-hosted)

```bash
# Build Docker image
docker build -t saas-chatbot-backend .

# Run container
docker run -p 8000:8000 \
  -e DATABASE_URL="postgresql://..." \
  -e GOOGLE_API_KEY="..." \
  saas-chatbot-backend

# Deploy to AWS EC2
# 1. Launch EC2 instance
# 2. Install dependencies
# 3. Clone repository
# 4. Set environment variables
# 5. Start with: systemctl start uvicorn
```

## Monitoring & Logging

### Frontend

```typescript
// Log API errors
console.error('API Error:', {
  endpoint: url,
  status: response.status,
  data: response.data
})

// Monitor performance
performance.mark('chat-send-start')
// ... operation ...
performance.mark('chat-send-end')
performance.measure('chat-send', 'chat-send-start', 'chat-send-end')
```

### Backend

```python
import logging
logger = logging.getLogger(__name__)

logger.info(f"Chat request: question='{q}' conv_id={c_id}")
logger.error(f"RAG error: {str(e)}")
logger.debug(f"Retrieved chunks: {len(chunks)}")
```

## Resources

- **Backend Docs**: See `backend/RAG_ADVANCED_FEATURES.md`
- **API Docs**: `http://localhost:8000/docs` (Swagger UI)
- **Database**: `postgresql://localhost:5432/saas_chatbot_dev`
- **Frontend Docs**: See `frontend/README.md`

## Support

For issues or questions:

1. Check the troubleshooting section above
2. Review backend logs: `tail -f backend/logs/app.log`
3. Check browser console (F12 → Console)
4. Review Network tab for failed requests
5. Verify all environment variables are set correctly

---

**Happy chatting!** 🚀
