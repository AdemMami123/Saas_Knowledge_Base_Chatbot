# Quick Start Guide - Testing RAG Chat

## ✅ Backend Status
Server is running at: **http://localhost:8000**

## API Documentation
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Available Chat Endpoints

### 1. **POST /api/chat** - Ask a Question
Send a question and get an AI-powered answer based on your documents.

```bash
# Using curl (PowerShell)
$headers = @{
    "X-Tenant-ID" = "YOUR_TENANT_ID"
}
$body = @{
    question = "What are the main features?"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/api/chat" -Method POST -Headers $headers -Body $body -ContentType "application/json" -WebSession $session
```

**Response:**
```json
{
  "answer": "Based on the documents...",
  "sources": [
    {
      "document_id": "uuid",
      "document_title": "doc.pdf",
      "chunk_content": "...",
      "similarity": 0.85
    }
  ],
  "conversation_id": "uuid",
  "error": null
}
```

### 2. **GET /api/chat/conversations** - List Conversations
Get all your chat conversations with message counts.

```bash
Invoke-RestMethod -Uri "http://localhost:8000/api/chat/conversations?skip=0&limit=20" -Method GET -Headers $headers -WebSession $session
```

### 3. **GET /api/chat/conversations/{id}** - Get Conversation Details
Retrieve a full conversation with all messages.

```bash
Invoke-RestMethod -Uri "http://localhost:8000/api/chat/conversations/{conversation_id}" -Method GET -Headers $headers -WebSession $session
```

### 4. **DELETE /api/chat/conversations/{id}** - Delete Conversation
Remove a conversation and all its messages.

```bash
Invoke-RestMethod -Uri "http://localhost:8000/api/chat/conversations/{conversation_id}" -Method DELETE -Headers $headers -WebSession $session
```

### 5. **GET /api/chat/usage** - Check Usage Stats
See your current usage vs plan limits.

```bash
Invoke-RestMethod -Uri "http://localhost:8000/api/chat/usage" -Method GET -Headers $headers -WebSession $session
```

**Response:**
```json
{
  "messages_used": 15,
  "messages_limit": 1000,
  "documents_used": 3,
  "documents_limit": 50,
  "storage_used_mb": 5.2,
  "storage_limit_mb": 500,
  "plan_name": "pro"
}
```

## Testing Workflow

### Step 1: Login and Get Tenant ID
1. Login through your frontend or via API
2. Note your tenant ID from the response or headers

### Step 2: Upload a Document
1. Go to http://localhost:3000/dashboard/documents
2. Upload a simple text file or PDF
3. Wait for processing to complete

### Step 3: Test Chat
1. Open Swagger UI: http://localhost:8000/docs
2. Click on **POST /api/chat** endpoint
3. Click "Try it out"
4. Enter your question in the request body:
   ```json
   {
     "question": "What is this document about?",
     "conversation_id": null,
     "document_ids": null
   }
   ```
5. Add X-Tenant-ID header (your frontend should do this automatically)
6. Execute and see the response!

### Step 4: Continue Conversation
1. Copy the `conversation_id` from the previous response
2. Send another question with the same `conversation_id`:
   ```json
   {
     "question": "Can you elaborate on that?",
     "conversation_id": "uuid-from-previous-response"
   }
   ```
3. The AI will have context from previous messages!

## Frontend Integration (Next Steps)

To integrate with your Next.js frontend, you'll need to:

1. **Create Chat Page** (`frontend/app/dashboard/chat/page.tsx`)
2. **Add Chat API Client Methods** (`frontend/lib/api-client.ts`)
3. **Create Chat UI Components**:
   - Message list with user/assistant bubbles
   - Input field with send button
   - Source citations display
   - Conversation sidebar

Example API client method:
```typescript
async chat(question: string, conversationId?: string, documentIds?: string[]) {
  const response = await this.client.post('/chat', {
    question,
    conversation_id: conversationId,
    document_ids: documentIds
  });
  return response.data;
}

async getConversations(skip = 0, limit = 20) {
  const response = await this.client.get('/chat/conversations', {
    params: { skip, limit }
  });
  return response.data;
}
```

## Troubleshooting

### "Tenant ID required" Error
- Make sure X-Tenant-ID header is set in all requests
- Frontend should automatically add this from the auth store

### "Monthly message limit exceeded"
- Check `/api/chat/usage` to see current usage
- Upgrade plan or wait for monthly reset

### No relevant context found
- Ensure documents are fully processed (status: "completed")
- Try more specific questions
- Check that documents contain relevant information

## Next Enhancements

1. **Enable Vector Search**: Generate embeddings during document ingestion
2. **Add Streaming**: Stream responses for better UX
3. **Improve Prompts**: Fine-tune system prompt for better answers
4. **Add Citations**: Show exact page numbers in sources
5. **Multi-document Queries**: Cross-reference multiple documents

---

**Status**: ✅ RAG chat system is fully operational!
**Access**: http://localhost:8000/docs
