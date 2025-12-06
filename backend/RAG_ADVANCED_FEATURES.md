# Advanced RAG Features

This document describes the advanced RAG (Retrieval Augmented Generation) features implemented in the SaaS chatbot.

## Overview

The chatbot now includes production-ready RAG capabilities beyond basic keyword search:

1. **Hybrid Search** - Combines vector similarity and keyword matching
2. **Streaming Responses** - Real-time token-by-token generation
3. **Query Reformulation** - Context-aware query improvement
4. **Conversation Utilities** - Auto-title generation, search, export

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Chat Endpoints                           │
│  - POST /api/chat (standard)                                │
│  - POST /api/chat/stream (real-time streaming)              │
│  - GET /api/chat/conversations/search                       │
│  - POST /api/chat/conversations/{id}/generate-title         │
│  - GET /api/chat/conversations/{id}/export                  │
└────────────────────┬────────────────────────────────────────┘
                     │
         ┌───────────┴──────────┐
         │                      │
         ▼                      ▼
┌──────────────────┐   ┌──────────────────┐
│   RAG Service    │   │  Conversation    │
│   (Core Logic)   │   │   Utilities      │
└────────┬─────────┘   └──────────────────┘
         │
    ┌────┴────┬──────────────┬─────────────┐
    │         │              │             │
    ▼         ▼              ▼             ▼
┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────────┐
│ Hybrid  │ │Streaming│ │ Query   │ │ Embeddings  │
│ Search  │ │ RAG     │ │Reformul.│ │ Enhanced    │
└─────────┘ └─────────┘ └─────────┘ └─────────────┘
     │            │           │             │
     └────────────┴───────────┴─────────────┘
                      │
                      ▼
          ┌──────────────────────┐
          │  PGVector Database   │
          │  + Keyword Search    │
          └──────────────────────┘
```

## Features

### 1. Hybrid Search

**File:** `app/services/rag_advanced.py` → `HybridSearchService`

Combines semantic vector search with traditional keyword matching for better retrieval accuracy.

#### How It Works:

1. **Vector Search** (when embeddings available):
   - Uses PGVector extension for cosine similarity
   - Searches 1536-dimensional embedding space
   - Returns semantically similar chunks

2. **Keyword Search** (always available):
   - PostgreSQL full-text search
   - Pattern matching with LIKE/ILIKE
   - Filters by document IDs and tenant

3. **Result Fusion**:
   - Uses **Reciprocal Rank Fusion (RRF)** algorithm
   - Formula: `score = weight / (60 + rank)`
   - Combines both result sets with configurable weights

#### Configuration:

```python
# Default weights
vector_weight = 0.7  # 70% semantic similarity
keyword_weight = 0.3  # 30% keyword matching

# Adjust based on your use case:
# - Technical docs: Higher vector weight (0.8/0.2)
# - Exact terms: Higher keyword weight (0.4/0.6)
```

#### Usage:

```python
from app.services.rag_advanced import HybridSearchService

hybrid_search = HybridSearchService(db=db, tenant_id=tenant_id)

results = await hybrid_search.hybrid_search(
    query="What is the refund policy?",
    k=5,  # Top 5 results
    document_ids=[doc_id1, doc_id2],  # Optional filter
    vector_weight=0.7,
    keyword_weight=0.3
)

# Returns: List of chunks with combined relevance scores
```

#### Fallback Strategy:

- If `OPENAI_API_KEY` not configured → uses keyword search only
- If no embeddings exist → uses keyword search only
- Graceful degradation ensures system always works

### 2. Streaming Responses

**File:** `app/api/routes/chat_streaming.py`

Provides real-time token-by-token response generation for better user experience.

#### Endpoint:

```
POST /api/chat/stream
Content-Type: application/json

{
  "question": "Explain the pricing tiers",
  "conversation_id": "optional-uuid",
  "document_ids": ["optional-filter"]
}
```

#### Response Format (Server-Sent Events):

```javascript
// Token events
data: {"type": "token", "content": "The"}
data: {"type": "token", "content": " pricing"}
data: {"type": "token", "content": " includes"}

// Source documents
data: {"type": "sources", "content": [{...}]}

// Conversation ID (for new conversations)
data: {"type": "conversation_id", "content": "uuid"}

// Completion signal
data: {"type": "done"}

// Error handling
data: {"type": "error", "content": "error message"}
```

#### Client Example (JavaScript):

```javascript
const eventSource = new EventSource('/api/chat/stream', {
  method: 'POST',
  headers: {
    'Authorization': 'Bearer YOUR_TOKEN',
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    question: "What is the refund policy?"
  })
});

let fullResponse = '';

eventSource.addEventListener('message', (event) => {
  const data = JSON.parse(event.data);
  
  switch(data.type) {
    case 'token':
      fullResponse += data.content;
      updateUI(fullResponse);  // Real-time update
      break;
    case 'sources':
      displaySources(data.content);
      break;
    case 'conversation_id':
      saveConversationId(data.content);
      break;
    case 'done':
      eventSource.close();
      break;
    case 'error':
      handleError(data.content);
      eventSource.close();
      break;
  }
});
```

### 3. Query Reformulation

**File:** `app/services/rag_advanced.py` → `QueryReformulationService`

Improves follow-up questions by making them standalone using conversation context.

#### Problem It Solves:

```
User: "What is the refund policy?"
AI: "You can request a refund within 30 days..."

User: "What about after that?"  ❌ Vague - lacks context
```

#### Solution:

```python
# Original query
original = "What about after that?"

# Reformulated with context
reformulated = "What is the refund policy after the initial 30-day period?"
```

#### How It Works:

1. Extracts last 3 conversation turns
2. Sends to Gemini with reformulation prompt
3. Generates standalone question
4. Uses reformulated query for retrieval

#### Usage:

```python
from app.services.rag_advanced import QueryReformulationService

reformulator = QueryReformulationService(db=db, tenant_id=tenant_id)

better_query = await reformulator.reformulate_query(
    original_query="What about after that?",
    conversation_id=conversation_uuid
)

# Use better_query for retrieval instead of original
```

### 4. Enhanced Embeddings

**File:** `app/services/embeddings_enhanced.py`

Async OpenAI client with batch processing for efficient embedding generation.

#### Features:

- **Async/await** for non-blocking operations
- **Batch processing** (100 texts per API call)
- **Rate limiting** (0.1s delays to avoid throttling)
- **Error handling** with retries
- **Configuration checking** (`is_configured()`)

#### Usage:

```python
from app.services.embeddings_enhanced import EmbeddingService

embedding_service = EmbeddingService()

# Single embedding
if embedding_service.is_configured():
    embedding = await embedding_service.generate_embedding("Hello world")
    # Returns: [0.123, -0.456, ..., 0.789] (1536 dimensions)

# Batch embeddings
texts = ["Text 1", "Text 2", ..., "Text 200"]
embeddings = await embedding_service.generate_embeddings_batch(texts)
# Returns: [[...], [...], ..., [...]]
```

#### Model:

- **Model:** `text-embedding-3-small`
- **Dimensions:** 1536
- **Cost:** ~$0.02 per 1M tokens
- **Speed:** ~10,000 tokens/second

### 5. Conversation Utilities

**File:** `app/services/conversation_utils.py`

Advanced conversation management features.

#### Auto-Title Generation

Generates concise, descriptive titles based on conversation content.

```python
# Endpoint
POST /api/chat/conversations/{id}/generate-title

# Response
{
  "id": "uuid",
  "title": "Refund Policy Questions",
  "created_at": "2024-01-15T10:30:00",
  "updated_at": "2024-01-15T10:35:00"
}
```

#### Conversation Search

Search by title or message content.

```python
# Endpoint
GET /api/chat/conversations/search?query=refund&limit=20

# Returns matching conversations
[
  {
    "id": "uuid",
    "title": "Refund Policy Questions",
    "created_at": "...",
    "updated_at": "..."
  }
]
```

#### Export Conversations

Export in multiple formats (Markdown, JSON, Text).

```python
# Endpoint
GET /api/chat/conversations/{id}/export?format=markdown

# Returns downloadable file
Content-Type: text/markdown
Content-Disposition: attachment; filename="conversation_uuid.markdown"

# Markdown Format
# Refund Policy Questions

*Created: 2024-01-15 10:30*

---

🧑 **You**:

What is the refund policy?

---

🤖 **Assistant**:

You can request a refund within 30 days of purchase...

*Sources:* Refund Policy Document

---
```

**Supported Formats:**
- `markdown` - Rich formatting with emojis
- `json` - Structured data with metadata
- `text` - Plain text format

### 6. Multi-Query Retrieval ✨ NEW

**File:** `app/services/multi_query_retrieval.py` | **Enhanced RAG:** `app/services/rag_service_enhanced.py`

Generates query variations to improve document retrieval coverage and accuracy.

#### How It Works:

1. **Generate Variations** - LLM creates 3-5 semantically similar but differently-phrased versions
2. **Parallel Retrieval** - Execute hybrid search for each variation
3. **Deduplicate** - Merge results, remove duplicates
4. **Smart Ranking** - Rank by frequency (found in N variations) + relevance score

#### Key Benefits:

- **Better Coverage** - Captures documents using different terminology
- **Higher Recall** - Finds more relevant documents overall
- **Confidence Scoring** - Chunks found in multiple variations rank higher
- **Fallback Handling** - Gracefully degrades to single query if needed

#### Configuration:

```env
MULTI_QUERY_ENABLED=true
MULTI_QUERY_NUM_VARIATIONS=3  # 1-5 variations
MULTI_QUERY_TEMPERATURE=0.7   # LLM temperature for variation generation
```

#### Usage:

**Option 1: Drop-in Replacement**
```python
from app.services.rag_service_enhanced import EnhancedRAGService

rag = EnhancedRAGService(db=db, tenant_id=tenant_id)
result = await rag.chat(question=question, ...)  # Multi-query automatic
```

**Option 2: Direct Use**
```python
from app.services.multi_query_retrieval import MultiQueryRetrieval

multi_query = MultiQueryRetrieval(db=db, tenant_id=tenant_id, num_variations=3)

results = await multi_query.multi_query_retrieve(
    original_query="What is the refund policy?",
    k=5
)

# Results include metadata:
for chunk in results:
    print(f"Content: {chunk.content}")
    print(f"Found in: {chunk.frequency_count}/3 variations")
    print(f"Score: {chunk.combined_relevance_score:.3f}")
```

#### Query Variation Example:

**Original:**
> "What is the refund policy?"

**Generated Variations:**
1. "What is the refund policy?" (original)
2. "Can I get a refund? What are the conditions?" (rephrased)
3. "How do I return items for a refund?" (more specific)

Each variation retrieves documents that might use different terminology, improving overall coverage.

#### Ranking Algorithm:

```
combined_score = (frequency_rank * 0.6) + (avg_relevance_score * 0.4)

Where:
- frequency_rank = (num_variations_found / total_variations)
- avg_relevance_score = average similarity score across variations

Example:
- Chunk found in 3/3 variations: freq_rank = 1.0
- Chunk found in 2/3 variations: freq_rank = 0.667
- Chunk found in 1/3 variations: freq_rank = 0.333
```

#### API Endpoints:

```
POST /api/chat/retrieval-debug
  → Debug endpoint showing query variations and retrieval process
  → Parameters: question, document_ids (optional)

GET /api/chat/multi-query/config
  → Get current multi-query configuration
  → Shows enabled status, num_variations, temperature
```

#### Performance:

| Metric | Single Query | Multi-Query (3x) |
|--------|--------------|------------------|
| Latency | 300-1000ms | 1-3 seconds |
| LLM Calls | 0 | 1 (variations) |
| Search Calls | 1 | 3 |
| Coverage | ~70% | ~90% |
| Precision | High | High |

#### Optimizations:

1. **Cache Variations** - Store query variations for repeated questions
2. **Reduce Variations** - Use 1-2 for simple queries, 3-4 for complex
3. **Early Filtering** - Only use multi-query for >10 documents
4. **Parallel Execution** - All variations searched simultaneously

#### Error Handling:

- Graceful fallback to single query if LLM fails
- Returns original query on any error
- Validation of response format (JSON, list, numbered)
- Automatic deduplication handling

## Integration Guide

### Step 1: Enable Embeddings (Optional but Recommended)

1. Get OpenAI API key: https://platform.openai.com/api-keys

2. Add to `.env`:
```env
OPENAI_API_KEY=sk-your-actual-api-key-here
```

3. Update `app/core/config.py` (if not already present):
```python
OPENAI_API_KEY: str = Field(default="", env="OPENAI_API_KEY")
```

4. Generate embeddings for existing documents:
```python
from app.services.embeddings_enhanced import EmbeddingService
from app.db.models import Document, DocumentChunk

embedding_service = EmbeddingService()

# For each chunk
for chunk in chunks:
    if not chunk.embedding:
        embedding = await embedding_service.generate_embedding(chunk.content)
        chunk.embedding = embedding
        await db.commit()
```

### Step 2: Update RAG Service to Use Hybrid Search

Modify `app/services/rag_service.py`:

```python
from app.services.rag_advanced import HybridSearchService

class RAGService:
    def __init__(self, db: AsyncSession, tenant_id: UUID):
        self.db = db
        self.tenant_id = tenant_id
        self.hybrid_search = HybridSearchService(db, tenant_id)
        # ... rest of init
    
    async def retrieve_relevant_chunks(
        self,
        query: str,
        document_ids: Optional[List[UUID]] = None,
        k: int = 5
    ):
        """Use hybrid search instead of keyword-only"""
        chunks = await self.hybrid_search.hybrid_search(
            query=query,
            k=k,
            document_ids=document_ids
        )
        return chunks
```

### Step 3: Add Auto-Title Generation

Update chat endpoint to auto-generate titles:

```python
@router.post("/chat")
async def chat(...):
    # ... existing chat logic
    
    # After first message exchange
    if is_new_conversation:
        from app.services.conversation_utils import ConversationUtilities
        
        conv_utils = ConversationUtilities(db=db, tenant_id=tenant.id)
        await conv_utils.update_conversation_title(conversation.id)
    
    return response
```

### Step 4: Implement Frontend Streaming

React/Next.js example:

```typescript
async function streamChat(question: string) {
  const response = await fetch('/api/chat/stream', {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({ question })
  });

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() || '';

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const data = JSON.parse(line.slice(6));
        
        switch (data.type) {
          case 'token':
            appendToMessage(data.content);
            break;
          case 'sources':
            displaySources(data.content);
            break;
          case 'conversation_id':
            setConversationId(data.content);
            break;
          case 'done':
            markComplete();
            break;
        }
      }
    }
  }
}
```

## Performance Considerations

### Embedding Generation

- **Batch size:** 100 texts per call (optimal for rate limits)
- **Delay:** 0.1s between batches
- **Cost:** ~$0.02 per 1M tokens
- **Throughput:** Process 10,000 chunks in ~2 minutes

### Vector Search

- **PGVector indexing:** Use IVFFlat for >10K vectors
```sql
CREATE INDEX ON document_chunks 
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);
```

- **Query speed:** Sub-100ms for 100K vectors with index

### Streaming

- **Latency:** First token in ~200-500ms
- **Throughput:** 20-50 tokens/second
- **Memory:** Minimal (streaming generator)

### Caching Strategy

```python
# Cache frequent queries
from functools import lru_cache
from hashlib import sha256

@lru_cache(maxsize=100)
def get_cached_chunks(query_hash: str):
    # Return cached results if available
    pass

# In retrieval
query_hash = sha256(query.encode()).hexdigest()
cached = get_cached_chunks(query_hash)
if cached:
    return cached
```

## Testing

### Test Hybrid Search

```bash
# 1. Upload a document with text content
curl -X POST http://localhost:8000/api/documents/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@test_document.pdf"

# 2. Chat with the document
curl -X POST http://localhost:8000/api/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is the main topic of this document?",
    "document_ids": ["doc-uuid"]
  }'
```

### Test Streaming

```bash
curl -X POST http://localhost:8000/api/chat/stream \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Explain the key points"
  }'
```

### Test Search

```bash
curl -X GET "http://localhost:8000/api/chat/conversations/search?query=refund&limit=10" \
  -H "Authorization: Bearer $TOKEN"
```

### Test Export

```bash
curl -X GET "http://localhost:8000/api/chat/conversations/{id}/export?format=markdown" \
  -H "Authorization: Bearer $TOKEN" \
  --output conversation.md
```

## Monitoring

### Key Metrics

1. **Retrieval Quality:**
   - Average similarity scores
   - User feedback on relevance
   - Click-through rate on sources

2. **Response Time:**
   - P50, P95, P99 latencies
   - Time to first token (streaming)
   - Total generation time

3. **Usage:**
   - Queries per second
   - Embedding API calls
   - Token consumption (Gemini + OpenAI)

### Logging

```python
logger.info(f"Hybrid search: query='{query}', results={len(chunks)}, avg_score={avg_score}")
logger.info(f"Streaming complete: tokens={token_count}, duration={duration}s")
logger.info(f"Query reformulation: '{original}' -> '{reformulated}'")
```

## Troubleshooting

### Issue: No results from vector search

**Cause:** Embeddings not generated for documents

**Solution:**
```python
# Check if embeddings exist
SELECT COUNT(*) FROM document_chunks WHERE embedding IS NOT NULL;

# Generate missing embeddings
python scripts/generate_embeddings.py
```

### Issue: Streaming connection drops

**Cause:** Timeout or network issues

**Solution:**
- Increase timeout in client
- Add heartbeat events every 30s
- Implement reconnection logic

### Issue: Slow hybrid search

**Cause:** No vector index

**Solution:**
```sql
-- Create index
CREATE INDEX idx_chunks_embedding ON document_chunks 
USING ivfflat (embedding vector_cosine_ops) 
WITH (lists = 100);

-- Verify index usage
EXPLAIN ANALYZE 
SELECT * FROM document_chunks 
ORDER BY embedding <=> '[0.1, 0.2, ...]' 
LIMIT 5;
```

## Future Enhancements

- [x] **Multi-query retrieval** (generate variations) ✅ IMPLEMENTED
- [ ] **Re-ranking models** (Cohere, Cross-encoder)
- [ ] **Contextual compression** (filter irrelevant content)
- [ ] **Chat history summarization** (compress long conversations)
- [ ] **A/B testing framework** (compare retrieval strategies)
- [ ] **User feedback loop** (learn from corrections)

## API Reference

Full endpoint documentation available at: http://localhost:8000/docs

### Chat Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/chat` | POST | Standard chat with RAG |
| `/api/chat/stream` | POST | Streaming chat responses |
| `/api/chat/conversations` | GET | List conversations |
| `/api/chat/conversations/{id}` | GET | Get single conversation |
| `/api/chat/conversations/{id}` | DELETE | Delete conversation |
| `/api/chat/conversations/search` | GET | Search conversations |
| `/api/chat/conversations/{id}/generate-title` | POST | Generate title |
| `/api/chat/conversations/{id}/export` | GET | Export conversation |
| `/api/chat/usage` | GET | Usage statistics |

## Support

For issues or questions, check:
- Swagger UI: http://localhost:8000/docs
- Logs: `backend/logs/app.log`
- Database: Check PGVector extension status with `SELECT * FROM pg_extension;`
