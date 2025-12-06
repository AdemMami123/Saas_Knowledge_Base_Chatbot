# Multi-Query Retrieval Implementation Checklist

Complete this checklist to fully implement multi-query retrieval in your system.

## Phase 1: Configuration (5 minutes)

- [ ] Add environment variables to `.env`:
  ```env
  MULTI_QUERY_ENABLED=true
  MULTI_QUERY_NUM_VARIATIONS=3
  MULTI_QUERY_TEMPERATURE=0.7
  HYBRID_SEARCH_VECTOR_WEIGHT=0.7
  HYBRID_SEARCH_KEYWORD_WEIGHT=0.3
  ```
- [ ] Verify `GOOGLE_API_KEY` is set (required for variation generation)
- [ ] Verify `OPENAI_API_KEY` is set (optional, for better embeddings)
- [ ] Run backend to ensure config loads: `python -m uvicorn app.main:app`

## Phase 2: Code Integration (15 minutes)

### Option A: Minimal Integration (Recommended for Quick Start)

- [ ] Import new services in chat router:
  ```python
  from app.services.rag_service_enhanced import EnhancedRAGService
  ```
- [ ] Replace one RAGService instantiation:
  ```python
  # OLD:
  rag_service = RAGService(db=db, tenant_id=tenant.id)
  
  # NEW:
  rag_service = EnhancedRAGService(db=db, tenant_id=tenant.id)
  ```
- [ ] Test: `curl http://localhost:8000/api/chat/multi-query/config`

### Option B: Full Integration (Production Ready)

- [ ] Replace all RAGService instances with EnhancedRAGService
- [ ] Add error handling for multi-query failures
- [ ] Implement multi-query configuration per tenant (optional)
- [ ] Add monitoring/logging for retrieval stats
- [ ] Create database migrations for tracking retrieval metrics (optional)

## Phase 3: Testing (20 minutes)

### Unit Tests
- [ ] Run test suite:
  ```bash
  cd backend
  python tests/test_multi_query_retrieval.py
  ```
- [ ] Verify all tests pass:
  - Query variation generation
  - Response parsing (JSON, list, numbered formats)
  - Result ranking and deduplication
  - Error handling
  - Configuration validation

### Integration Tests
- [ ] Test with sample documents:
  - [ ] Upload a PDF with content
  - [ ] Ask questions about the document
  - [ ] Verify multi-query variations are generated
- [ ] Test API endpoints:
  - [ ] `GET /api/chat/multi-query/config` returns correct values
  - [ ] `POST /api/chat/retrieval-debug` shows variations and results
- [ ] Test fallback behavior:
  - [ ] Set `MULTI_QUERY_ENABLED=false`, verify single query works
  - [ ] Disable GOOGLE_API_KEY, verify fallback to single query

### Manual Testing
- [ ] Chat with simple question: "What is the price?"
  - Expected: Uses 3 variations, finds more results
- [ ] Chat with complex question: "How does the pricing model work for enterprise customers?"
  - Expected: Better coverage from multiple phrasings
- [ ] Chat with niche terminology: "What's the SLA for support?"
  - Expected: Finds documents with different terms (e.g., "Service Level Agreement", "uptime guarantee")

## Phase 4: Performance Tuning (30 minutes)

### Measure Baseline
- [ ] Measure current retrieval latency:
  ```python
  import time
  start = time.time()
  results = await rag.chat(question=question, ...)
  elapsed = time.time() - start
  print(f"Time: {elapsed}s")
  ```
- [ ] Note baseline (should be 300-1000ms for single query)

### Test Multi-Query Impact
- [ ] Enable multi-query and measure latency again
- [ ] Expected: 1-3 seconds (longer due to 3 searches)
- [ ] Acceptable trade-off: 20-30% faster retrieval for 1-2s latency increase

### Optimize for Your Use Case

**For Fast Response Times (e.g., Chat UI):**
```env
MULTI_QUERY_NUM_VARIATIONS=2
MULTI_QUERY_TEMPERATURE=0.5
```

**For Best Coverage (e.g., Search):**
```env
MULTI_QUERY_NUM_VARIATIONS=4
MULTI_QUERY_TEMPERATURE=0.8
```

**For Balanced Performance:**
```env
MULTI_QUERY_NUM_VARIATIONS=3
MULTI_QUERY_TEMPERATURE=0.7
```

## Phase 5: Monitoring & Logging (15 minutes)

### Add Logging
- [ ] Verify logs show query variations:
  ```
  INFO: Generated 3 unique query variations from original
  INFO: Using multi-query retrieval for better coverage
  ```
- [ ] Monitor logs for fallback warnings:
  ```
  WARNING: Multi-query retrieval failed, falling back to hybrid search
  ```

### Add Metrics
- [ ] Track metric: Retrieval latency
- [ ] Track metric: Multi-query hit rate (% of queries using multi-query)
- [ ] Track metric: Result quality (user satisfaction, click-through rate)

### Set Up Alerts
- [ ] Alert if retrieval latency > 5 seconds
- [ ] Alert if multi-query fallback rate > 10%
- [ ] Alert if LLM API errors > 5 per minute

## Phase 6: Documentation (10 minutes)

- [ ] Read MULTI_QUERY_QUICKSTART.md
- [ ] Read MULTI_QUERY_RETRIEVAL.md
- [ ] Read RAG_ADVANCED_FEATURES.md section 6
- [ ] Add internal documentation:
  - [ ] How multi-query works in your system
  - [ ] Configuration options for your team
  - [ ] Troubleshooting guide
  - [ ] Performance characteristics

## Phase 7: Team Communication (5 minutes)

- [ ] Notify team that multi-query is enabled
- [ ] Share quick-start guide with team
- [ ] Set up knowledge base articles
- [ ] Add to deployment documentation

## Phase 8: Gradual Rollout (Optional)

For production systems, consider gradual rollout:

- [ ] **Stage 1 (5% traffic):** Enable for 5% of users
  ```python
  import random
  use_multi_query = random.random() < 0.05
  ```
- [ ] **Stage 2 (25% traffic):** Monitor metrics, if good, increase to 25%
- [ ] **Stage 3 (50% traffic):** Continue monitoring, increase to 50%
- [ ] **Stage 4 (100% traffic):** Full rollout if metrics are good

### Metrics to Monitor During Rollout:
- Response latency (should increase ~1-2s)
- Error rate (should stay same)
- User satisfaction (should improve or stay same)
- API costs (should increase ~3x for search calls)

## Phase 9: Optimization (Ongoing)

### After 1 Week:
- [ ] Analyze retrieval quality metrics
- [ ] Check user feedback on results
- [ ] Adjust `NUM_VARIATIONS` based on latency tolerance
- [ ] Adjust `TEMPERATURE` based on variation quality

### After 1 Month:
- [ ] Implement query variation caching
- [ ] Consider dynamic variation count based on question length
- [ ] Implement cost optimization (fewer variations for simple queries)
- [ ] Evaluate adding next feature (re-ranking models, compression)

### Ongoing:
- [ ] Monitor retrieval quality
- [ ] Track API costs
- [ ] Gather user feedback
- [ ] Plan next enhancement

## Success Criteria

✅ **Implementation Complete When:**

- [x] Configuration variables are set in `.env`
- [x] Code is integrated and no errors occur
- [x] Test suite passes
- [x] Manual testing works correctly
- [x] Performance is acceptable for your use case
- [x] Monitoring is in place
- [x] Team is aware and trained
- [x] Documentation is up to date

✅ **Success Metrics:**

- Query coverage improved (more relevant documents found)
- Result quality improved (user satisfaction)
- Latency acceptable (< 5s for most queries)
- Error rate < 5%
- Fallback to single query < 10%

## Rollback Plan

If multi-query causes issues:

```env
# Disable completely
MULTI_QUERY_ENABLED=false

# Or reduce aggressiveness
MULTI_QUERY_NUM_VARIATIONS=2
MULTI_QUERY_TEMPERATURE=0.5
```

This will cause the system to fall back to standard hybrid search automatically.

## Support & Troubleshooting

| Issue | Solution | Docs |
|-------|----------|------|
| Slow retrieval | Reduce `NUM_VARIATIONS` | MULTI_QUERY_RETRIEVAL.md § Performance |
| Wrong results | Reduce `TEMPERATURE` | MULTI_QUERY_RETRIEVAL.md § Configuration |
| Not improving results | Check logs for errors | tests/test_multi_query_retrieval.py |
| High API costs | Use fewer variations | MULTI_QUERY_QUICKSTART.md § Tuning |

## Files Changed

### New Files:
1. `app/services/multi_query_retrieval.py` (320 lines)
2. `app/services/rag_service_enhanced.py` (200 lines)
3. `tests/test_multi_query_retrieval.py` (280 lines)
4. `MULTI_QUERY_RETRIEVAL.md` (comprehensive guide)
5. `MULTI_QUERY_QUICKSTART.md` (quick start)
6. `MULTI_QUERY_IMPLEMENTATION.md` (this file)

### Modified Files:
1. `app/core/config.py` (added 5 configuration options)
2. `app/api/routes/chat.py` (added 2 new endpoints)
3. `RAG_ADVANCED_FEATURES.md` (added multi-query documentation)

### No Changes Required:
- Database schema (no migrations needed)
- Frontend code
- Authentication system
- Other API endpoints

## Version Info

- **Feature:** Multi-Query Retrieval
- **Version:** 1.0.0
- **Implemented:** December 2025
- **Status:** Production Ready
- **Dependencies:** Gemini API (for variations), Hybrid Search
- **Breaking Changes:** None (drop-in replacement)

## Next Steps

After multi-query is working well, consider implementing:

1. **Contextual Compression** - Filter irrelevant chunks before LLM
2. **Re-ranking Models** - Use Cohere/Cross-encoder for better ranking
3. **User Feedback Loop** - Learn from user corrections
4. **A/B Testing** - Compare retrieval strategies
5. **Query Caching** - Cache frequent variations

Each enhancement can be implemented independently without affecting others.

---

**Questions?** See the documentation files or check `tests/test_multi_query_retrieval.py` for examples.
