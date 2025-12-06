# Multi-Query Retrieval Implementation Guide

## Overview

Multi-query retrieval is an advanced RAG technique that improves document retrieval coverage and accuracy by:

1. **Generating query variations** - Creating 3-5 semantically similar but differently-phrased versions of the original question
2. **Parallel retrieval** - Executing hybrid search for each variation
3. **Intelligent deduplication** - Merging results and removing duplicates
4. **Smart ranking** - Ranking results by frequency (how many variations found them) and relevance score

This approach is particularly effective for:
- Complex questions with multiple interpretations
- Domain-specific terminology variations
- Questions that might be phrased differently in documents
- Improving recall (finding more relevant documents)

## Architecture

```
User Question
    ↓
Query Variation Generation (LLM)
    ├─ Original query
    ├─ Variation 1
    ├─ Variation 2
    ├─ Variation 3 (configurable 1-5)
    └─ Variation N
    ↓
Parallel Hybrid Search (for each variation)
    ├─ Vector similarity search
    └─ Keyword search
    ↓
Result Aggregation
    ├─ Collect all results
    └─ Track frequency
    ↓
Deduplication & Ranking
    ├─ Remove duplicate chunks
    ├─ Frequency-based ranking
    └─ Score-based ranking
    ↓
Final Results (Top K)
```

## Installation & Configuration

### 1. Configuration

Add to `.env`:

```env
# Multi-Query Retrieval
MULTI_QUERY_ENABLED=true
MULTI_QUERY_NUM_VARIATIONS=3
MULTI_QUERY_TEMPERATURE=0.7

# Hybrid Search (used by multi-query)
HYBRID_SEARCH_VECTOR_WEIGHT=0.7
HYBRID_SEARCH_KEYWORD_WEIGHT=0.3

# Query Reformulation (complementary feature)
QUERY_REFORMULATION_ENABLED=true
QUERY_REFORMULATION_CONTEXT_TURNS=3
```

### 2. Environment Variables Explained

**MULTI_QUERY_NUM_VARIATIONS** (1-5, default: 3)
- Number of query variations to generate
- Trade-off: More variations = better coverage, more API calls
- Recommended: 3-4 for balanced performance

**MULTI_QUERY_TEMPERATURE** (0.0-1.0, default: 0.7)
- Controls creativity of variation generation
- 0.0 = Deterministic, same variations every time
- 1.0 = Maximum creativity, highly diverse variations
- Recommended: 0.7 for balanced diversity without randomness

**HYBRID_SEARCH_VECTOR_WEIGHT** and **HYBRID_SEARCH_KEYWORD_WEIGHT**
- Controls balance between semantic and keyword search
- Recommended defaults: 0.7 / 0.3
- Adjust based on your document types

## Usage

### Option 1: Drop-in Replacement (Recommended)

Replace the standard RAG service with the enhanced version:

```python
# In chat.py or your chat handler
from app.services.rag_service_enhanced import EnhancedRAGService

# Create enhanced service instead of base RAGService
rag_service = EnhancedRAGService(db=db, tenant_id=tenant.id)

# Use normally - multi-query is automatic if configured
result = await rag_service.chat(
    question="What is the refund policy?",
    conversation_id=conversation_id,
    user_id=user.id,
    document_ids=document_ids
)
```

### Option 2: Explicit Multi-Query Retrieval

Use the multi-query service directly:

```python
from app.services.multi_query_retrieval import MultiQueryRetrieval
from app.services.rag_advanced import HybridSearchService

# Initialize
hybrid_search = HybridSearchService(db=db, tenant_id=tenant_id)
multi_query = MultiQueryRetrieval(
    db=db,
    tenant_id=tenant_id,
    hybrid_search=hybrid_search,
    num_variations=3,
    temperature=0.7
)

# Retrieve with multiple query variations
results = await multi_query.multi_query_retrieve(
    original_query="What is the refund policy?",
    k=5,  # Return top 5 results
    document_ids=document_ids,  # Optional filter
    vector_weight=0.7,
    keyword_weight=0.3
)

# Results include metadata
for chunk in results:
    print(f"Chunk: {chunk.content[:100]}...")
    print(f"  Frequency: {chunk.frequency_count}/3 variations found it")
    print(f"  Combined Score: {chunk.combined_relevance_score:.3f}")
```

### Option 3: With Statistics

Get retrieval debug information:

```python
rag_service = EnhancedRAGService(db=db, tenant_id=tenant.id)

# Get debug info about retrieval
debug_info = await rag_service.get_retrieval_debug_info(
    question="What is the refund policy?",
    document_ids=document_ids
)

print("Query Variations Generated:")
for var in debug_info['variations']:
    print(f"  - {var}")

print("\nTop Results:")
for result in debug_info['results']:
    print(f"  - {result['document_title']}")
    print(f"    Frequency: {result['frequency_rank']:.1%}")
    print(f"    Score: {result['combined_score']:.3f}")
```

## API Endpoints

### POST /api/chat/retrieval-debug

Debug endpoint to see how multi-query retrieval processes a question.

**Request:**
```bash
curl -X POST http://localhost:8000/api/chat/retrieval-debug \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is the refund policy?",
    "document_ids": ["uuid1", "uuid2"]  # optional
  }'
```

**Response:**
```json
{
  "status": "success",
  "debug_info": {
    "original_query": "What is the refund policy?",
    "num_variations": 3,
    "variations": [
      "What is the refund policy?",
      "Can I get a refund? What are the conditions?",
      "How do refunds work?"
    ],
    "results_count": 5,
    "results": [
      {
        "document_id": "uuid-1",
        "chunk_id": "uuid-chunk-1",
        "frequency": 3,
        "frequency_rank": 1.0,
        "combined_score": 0.885,
        "preview": "Our refund policy allows customers to request refunds within 30 days..."
      },
      {
        "document_id": "uuid-2",
        "chunk_id": "uuid-chunk-2",
        "frequency": 2,
        "frequency_rank": 0.667,
        "combined_score": 0.742,
        "preview": "Refund processing typically takes 5-7 business days..."
      }
    ]
  }
}
```

### GET /api/chat/multi-query/config

Get current multi-query configuration.

**Request:**
```bash
curl -X GET http://localhost:8000/api/chat/multi-query/config \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response:**
```json
{
  "multi_query": {
    "enabled": true,
    "num_variations": 3,
    "temperature": 0.7
  },
  "hybrid_search": {
    "vector_weight": 0.7,
    "keyword_weight": 0.3
  },
  "query_reformulation": {
    "enabled": true,
    "context_turns": 3
  }
}
```

## How It Works: Example

### Scenario: User asks about refund policy

**Input Question:**
> "What is the refund policy?"

**Step 1: Generate Variations** (using Gemini with temperature=0.7)
```
1. "What is the refund policy?" (original)
2. "Can customers request refunds? What are the conditions?" (rephrased)
3. "How long do I have to return items for a refund?" (more specific)
```

**Step 2: Hybrid Search for Each Variation**
```
Variation 1 Results:
  - Chunk A (similarity: 0.92) ← Document: Refund Policy v3
  - Chunk B (similarity: 0.87)
  - Chunk C (similarity: 0.81)

Variation 2 Results:
  - Chunk A (similarity: 0.89) ← DUPLICATE (found again)
  - Chunk D (similarity: 0.76)
  - Chunk E (similarity: 0.71)

Variation 3 Results:
  - Chunk A (similarity: 0.85) ← DUPLICATE (found 3rd time)
  - Chunk F (similarity: 0.68)
```

**Step 3: Deduplicate & Aggregate**
```
Chunk A: Found 3/3 variations, avg score: 0.887
Chunk B: Found 1/3 variations, avg score: 0.870
Chunk D: Found 1/3 variations, avg score: 0.760
Chunk C: Found 1/3 variations, avg score: 0.810
Chunk E: Found 1/3 variations, avg score: 0.710
```

**Step 4: Rank by Frequency + Score**
```
Ranking = (frequency_rank * 0.6) + (avg_score * 0.4)

Chunk A: (1.0 * 0.6) + (0.887 * 0.4) = 0.955 ← #1 (BEST)
Chunk C: (0.333 * 0.6) + (0.810 * 0.4) = 0.523
Chunk B: (0.333 * 0.6) + (0.870 * 0.4) = 0.548
Chunk D: (0.333 * 0.6) + (0.760 * 0.4) = 0.504
Chunk E: (0.333 * 0.6) + (0.710 * 0.4) = 0.484
```

**Final Results (Top 5):**
1. Chunk A - "Our refund policy allows..." (score: 0.955)
2. Chunk B - "Customers can request refunds..." (score: 0.548)
3. Chunk C - "30-day refund window..." (score: 0.523)
4. Chunk D - "How to request a refund..." (score: 0.504)
5. Chunk E - "Processing timeline..." (score: 0.484)

## Performance Considerations

### Cost
- **LLM API calls:** 1 call to generate variations (minimal cost)
- **Hybrid search calls:** N calls (one per variation)
- **Total:** ~3-4x more search operations than single query

### Latency
- **Variation generation:** 200-500ms (Gemini)
- **Parallel search:** 300-1000ms (per variation)
- **Ranking:** 10-50ms
- **Total:** ~1-3 seconds (vs 300-1000ms for single query)

### Optimization Strategies

**1. Cache Query Variations**
```python
from functools import lru_cache

@lru_cache(maxsize=100)
async def get_cached_variations(query_hash: str):
    # Return cached variations if available
    pass
```

**2. Reduce Number of Variations**
```python
# For simple queries, use 1-2 variations
# For complex queries, use 3-5 variations
num_variations = 2 if len(question) < 20 else 3
```

**3. Filter Early**
```python
# Only use multi-query if document count > threshold
if len(document_ids) > 10:
    use_multi_query = True
else:
    use_multi_query = False  # Single query is faster for few docs
```

## Troubleshooting

### Issue: Slow Retrieval
**Solution:** Reduce `MULTI_QUERY_NUM_VARIATIONS` or disable multi-query for large result sets

### Issue: Irrelevant Results from Variations
**Solution:** Reduce `MULTI_QUERY_TEMPERATURE` to 0.5 for more focused variations

### Issue: LLM Returns Invalid Format
**Solution:** Service has fallback JSON parsing - check logs for parse errors

### Issue: Memory Usage High
**Solution:** Reduce `k` parameter (results per variation) and use pagination

## Testing

Run the test suite:

```bash
cd backend
python tests/test_multi_query_retrieval.py
```

Tests cover:
- Query variation generation
- Response parsing (JSON, list, numbered formats)
- Result deduplication and ranking
- Error handling and fallbacks
- Configuration validation

## Integration Checklist

- [ ] Add configuration to `.env`
- [ ] Import `EnhancedRAGService` in chat router
- [ ] Update chat endpoint to use enhanced service
- [ ] Test with various question types
- [ ] Monitor performance metrics
- [ ] Tune `NUM_VARIATIONS` and `TEMPERATURE` based on results
- [ ] Implement caching for frequently asked questions
- [ ] Add monitoring/alerting for retrieval quality

## Advanced Configuration

### Dynamic Variation Count

Adjust variations based on question complexity:

```python
def get_num_variations(question: str) -> int:
    # Simple questions: fewer variations
    if len(question) < 30:
        return 2
    # Medium questions: standard variations
    elif len(question) < 100:
        return 3
    # Complex questions: more variations
    else:
        return 4

# Use in service
num_vars = get_num_variations(question)
multi_query = MultiQueryRetrieval(
    db=db,
    tenant_id=tenant_id,
    num_variations=num_vars
)
```

### Weighted Ranking

Customize ranking weights based on domain:

```python
# Default: 60% frequency, 40% score
# For customer support: 70% frequency, 30% score
combined_score = (frequency * 0.7) + (avg_score * 0.3)

# For technical docs: 50% frequency, 50% score
combined_score = (frequency * 0.5) + (avg_score * 0.5)
```

## Monitoring & Metrics

Key metrics to track:

1. **Query Coverage**
   - % of queries with multi-match results
   - Average frequency per query

2. **Retrieval Quality**
   - User satisfaction with results
   - Click-through rate on sources
   - Query reformulation rate (higher = better coverage)

3. **Performance**
   - Retrieval latency (P50, P95, P99)
   - Cache hit rate for variations
   - API cost per query

4. **Variation Quality**
   - Are variations actually different?
   - Do they match different documents?
   - User feedback on variation helpfulness

## References

- Paper: [Multi-Query: Aliasing the Thick Database" (Ramaswamy et al.)](https://arxiv.org/abs/1901.08941)
- Similar technique: [Multi-Perspective Question Answering (MPQA)](https://github.com/allenai/allennlp)
- Industry implementation: [Anthropic's Prompt Expansion](https://www.anthropic.com/)

## Next Steps

After implementing multi-query retrieval, consider:
1. **Contextual Compression** - Filter irrelevant chunks before LLM
2. **Re-ranking Models** - Use Cohere/Cross-encoders for better ranking
3. **User Feedback Loop** - Learn from user corrections
4. **A/B Testing** - Compare retrieval strategies
