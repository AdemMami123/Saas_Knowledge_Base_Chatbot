# Multi-Query Retrieval - Architecture & Flow Diagrams

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          USER QUERY                                      │
│                      "What is refund policy?"                           │
└─────────────────────────┬───────────────────────────────────────────────┘
                          │
                          ▼
        ┌─────────────────────────────────────┐
        │  Chat Endpoint (/api/chat)          │
        │  Receives user question              │
        └────────────────┬────────────────────┘
                         │
                         ▼
        ┌──────────────────────────────────────────┐
        │   EnhancedRAGService                     │
        │   (Drop-in replacement for RAGService)  │
        └────────────────┬─────────────────────────┘
                         │
            ┌────────────┴────────────┐
            │                         │
            ▼                         ▼
    ┌──────────────────┐   ┌──────────────────────┐
    │ Multi-Query      │   │ Standard Hybrid      │
    │ Enabled?         │   │ Search (Fallback)    │
    │ Check Config     │   │                      │
    └────────┬─────────┘   └──────────────────────┘
             │
        ┌────┴─────┐
        │ YES      │ NO
        ▼          ▼
    ┌─────────────────────────────────────┐
    │ MultiQueryRetrieval Service         │  → Go to: Hybrid Search
    │ • Generate query variations         │
    │ • Parallel retrieval                │
    │ • Dedup & rank                      │
    └────────────┬────────────────────────┘
                 │
                 ▼
    ┌─────────────────────────────────────┐
    │ Final Results (Top K chunks)        │
    │ With frequency & combined scores    │
    └────────────┬────────────────────────┘
                 │
                 ▼
    ┌─────────────────────────────────────┐
    │ Generate Answer (LLM)               │
    │ • Create response from chunks       │
    │ • Format sources                    │
    └────────────┬────────────────────────┘
                 │
                 ▼
    ┌─────────────────────────────────────┐
    │ ChatResponse                        │
    │ • answer: AI-generated text         │
    │ • sources: Documents cited          │
    │ • conversation_id: For continuity   │
    └─────────────────────────────────────┘
```

## Multi-Query Retrieval Flow

```
                    ORIGINAL QUESTION
                 "What is refund policy?"
                          │
                          ▼
    ┌──────────────────────────────────────────┐
    │  QueryVariationGenerator                  │
    │  (Uses Gemini with temperature=0.7)      │
    │                                           │
    │  Prompt: Generate 3 variations             │
    │  - Different wording                      │
    │  - Same meaning                           │
    │  - Natural language                       │
    └──────────────┬───────────────────────────┘
                   │
        ┌──────────┴──────────┬──────────┐
        │                     │          │
        ▼                     ▼          ▼
    VAR 1:              VAR 2:        VAR 3:
    "What is the       "Can I get     "How long
    refund policy?"    a refund?"     can I return
                                      items?"
        │                    │          │
        └────────┬───────────┴──────────┘
                 │
        ┌────────▼────────────────────────────────────────┐
        │ Parallel Execution: Hybrid Search                │
        │ (Vector + Keyword for each variation)           │
        └────┬──────────────┬──────────────┬──────────────┘
             │              │              │
             ▼              ▼              ▼
         Results 1      Results 2      Results 3
         ┌─────────┐    ┌─────────┐    ┌─────────┐
         │ Chunk A │    │ Chunk A │    │ Chunk A │
         │ (0.92)  │    │ (0.89)  │    │ (0.85)  │
         ├─────────┤    ├─────────┤    ├─────────┤
         │ Chunk B │    │ Chunk D │    │ Chunk F │
         │ (0.87)  │    │ (0.76)  │    │ (0.68)  │
         ├─────────┤    ├─────────┤    ├─────────┤
         │ Chunk C │    │ Chunk E │    │         │
         │ (0.81)  │    │ (0.71)  │    │         │
         └─────────┘    └─────────┘    └─────────┘
             │              │              │
             └──────────────┬──────────────┘
                            │
                ┌───────────▼───────────┐
                │ DEDUPLICATION PHASE   │
                │                       │
                │ Chunk A: 3/3 ← BEST   │
                │ Chunk B: 1/3          │
                │ Chunk C: 1/3          │
                │ Chunk D: 1/3          │
                │ Chunk E: 1/3          │
                │ Chunk F: 1/3          │
                └───────────┬───────────┘
                            │
                ┌───────────▼───────────────────────────────┐
                │ RANKING PHASE                              │
                │ Score = (freq * 0.6) + (relevance * 0.4) │
                │                                            │
                │ 1. Chunk A: 0.955 ← Ranked #1            │
                │ 2. Chunk B: 0.548                         │
                │ 3. Chunk C: 0.523                         │
                │ 4. Chunk D: 0.504                         │
                │ 5. Chunk E: 0.484                         │
                │ 6. Chunk F: 0.445                         │
                └───────────┬───────────────────────────────┘
                            │
                ┌───────────▼───────────┐
                │ RETURN TOP K          │
                │                       │
                │ [Chunk A, B, C, D, E] │
                │ (with scores)         │
                └───────────────────────┘
```

## Data Flow Diagram

```
┌──────────────────────────────────────────────────────────────────┐
│                         INPUT LAYER                              │
│                                                                  │
│   User Question → API Request → Chat Router → Chat Service     │
└────────────────────┬─────────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────────┐
│                    PROCESSING LAYER                             │
│                                                                 │
│   ┌─────────────────────────────────────────────────────────┐  │
│   │ EnhancedRAGService                                      │  │
│   │                                                         │  │
│   │  ┌────────────────────────────────────────────────────┐ │  │
│   │  │ Check if Multi-Query Enabled                       │ │  │
│   │  │   ├─ MULTI_QUERY_ENABLED = true/false             │ │  │
│   │  │   ├─ MULTI_QUERY_NUM_VARIATIONS = 1-5             │ │  │
│   │  │   └─ MULTI_QUERY_TEMPERATURE = 0.0-1.0            │ │  │
│   │  └────────────────────────────────────────────────────┘ │  │
│   │                      │                                    │  │
│   │   ┌──────────────────┴────────────────────────┐           │  │
│   │   │                                           │           │  │
│   │   ▼                                           ▼           │  │
│   │ ┌──────────────────┐              ┌────────────────────┐ │  │
│   │ │ MultiQueryRetrieval              │ HybridSearch      │ │  │
│   │ │                                  │ (Fallback)        │ │  │
│   │ │ 1. GenerateVariations()         │                  │ │  │
│   │ │ 2. ParallelRetrieve()           │ • VectorSearch    │ │  │
│   │ │ 3. DedupAndRank()               │ • KeywordSearch   │ │  │
│   │ │ 4. ReturnTopK()                 │ • FusionRanking   │ │  │
│   │ └──────────────────┘              └────────────────────┘ │  │
│   │                                                          │  │
│   └──────────────────────────────────────────────────────────┘  │
│                           │                                      │
└───────────────────────────┼──────────────────────────────────────┘
                            │
┌───────────────────────────▼──────────────────────────────────────┐
│                     RETRIEVAL LAYER                              │
│                                                                  │
│   DocumentChunks (with metadata)                                │
│   ├─ document_id                                               │
│   ├─ content                                                   │
│   ├─ relevance_score (from hybrid search)                      │
│   ├─ frequency_rank (multi-query specific)                     │
│   └─ combined_relevance_score (final ranking)                  │
└───────────────────────────┬──────────────────────────────────────┘
                            │
┌───────────────────────────▼──────────────────────────────────────┐
│                    GENERATION LAYER                             │
│                                                                  │
│   Gemini LLM                                                     │
│   • Input: question + retrieved chunks                          │
│   • Process: Generate answer with citations                     │
│   • Output: Final response + sources                            │
└───────────────────────────┬──────────────────────────────────────┘
                            │
┌───────────────────────────▼──────────────────────────────────────┐
│                    OUTPUT LAYER                                  │
│                                                                  │
│   ChatResponse                                                   │
│   {                                                              │
│     "answer": "AI-generated answer...",                         │
│     "sources": [                                                 │
│       {"document_id": "...", "content": "..."}                  │
│     ],                                                           │
│     "conversation_id": "uuid",                                  │
│     "tokens_used": 150                                          │
│   }                                                              │
└──────────────────────────────────────────────────────────────────┘
```

## Component Interaction Diagram

```
                         ┌─────────────────────┐
                         │  Config (settings)  │
                         └──────────┬──────────┘
                                    │
        ┌───────────────────────────┼────────────────────────┐
        │                           │                        │
        ▼                           ▼                        ▼
    ┌─────────────────┐    ┌──────────────────┐    ┌──────────────┐
    │ MultiQuery      │    │ HybridSearch     │    │ RAGService   │
    │ Retrieval       │    │ (Vector+Keyword) │    │ (Base)       │
    │                 │    │                  │    │              │
    │ • Gemini API    │    │ • PGVector       │    │ • LLM Calls  │
    │ • Variation Gen │    │ • PostgreSQL     │    │ • History    │
    │ • Deduplication │    │ • Ranking        │    │ • Streaming  │
    └────────┬────────┘    └────────┬─────────┘    └────────┬─────┘
             │                      │                       │
             └──────────┬───────────┴──────────┬────────────┘
                        │                      │
                        ▼                      ▼
            ┌────────────────────────────────────────────┐
            │   EnhancedRAGService                       │
            │   (Orchestrator)                           │
            │                                            │
            │   Routes to:                               │
            │   • Multi-Query (if enabled)              │
            │   • Hybrid Search (fallback)              │
            │   • Base RAGService (final generation)    │
            └────────────┬─────────────────────────────┘
                         │
         ┌───────────────┼───────────────┐
         │               │               │
         ▼               ▼               ▼
    ┌────────┐     ┌─────────┐    ┌──────────┐
    │Database│     │ Redis   │    │   LLM    │
    │ (PG+   │     │ (Cache) │    │ (Gemini) │
    │ Vector)│     │         │    │          │
    └────────┘     └─────────┘    └──────────┘
```

## State Diagram: Query Processing

```
                          START
                            │
                            ▼
                    ┌──────────────┐
                    │ RECEIVE      │
                    │ QUESTION     │
                    └──────┬───────┘
                           │
                           ▼
                    ┌──────────────────────┐
                    │ CHECK                │
                    │ MULTI_QUERY_ENABLED? │
                    └──────┬───────────────┘
                    ┌──────┴──────┐
                    │             │
                NO  ▼             ▼  YES
            ┌──────────────┐  ┌──────────────────────┐
            │ HYBRID       │  │ GENERATE             │
            │ SEARCH       │  │ VARIATIONS (Gemini)  │
            │ (Single Q)   │  └──────┬───────────────┘
            └──────┬───────┘         │
                   │                 ▼
                   │          ┌──────────────────┐
                   │          │ PARALLEL         │
                   │          │ SEARCH           │
                   │          │ (All variations) │
                   │          └──────┬───────────┘
                   │                 │
                   │                 ▼
                   │          ┌──────────────────┐
                   │          │ DEDUPLICATE      │
                   │          │ RESULTS          │
                   │          └──────┬───────────┘
                   │                 │
                   │                 ▼
                   │          ┌──────────────────┐
                   │          │ RANK             │
                   │          │ (Frequency +     │
                   │          │  Score)          │
                   │          └──────┬───────────┘
                   │                 │
                   └────────┬────────┘
                            │
                            ▼
                    ┌──────────────┐
                    │ RETRIEVED    │
                    │ CHUNKS (Top K)
                    └──────┬───────┘
                           │
                           ▼
                    ┌──────────────┐
                    │ GENERATE     │
                    │ ANSWER       │
                    │ (LLM)        │
                    └──────┬───────┘
                           │
                           ▼
                    ┌──────────────┐
                    │ FORMAT       │
                    │ RESPONSE     │
                    └──────┬───────┘
                           │
                           ▼
                    ┌──────────────┐
                    │ RETURN       │
                    │ CHATRESPONSE │
                    └──────┬───────┘
                           │
                           ▼
                          END
```

## Performance Comparison: Single vs Multi-Query

```
Timeline Visualization (not to scale):

SINGLE QUERY PATH:
┌─────────────────────────────────────────────────┐
│ 1. Receive Question: ★─────────────────────── (0ms)
│ 2. Hybrid Search:    ───────────★───────────── (300-1000ms)
│ 3. Generate Answer:  ─────────────────★─────── (500-2000ms)
│ 4. Return Response:  ──────────────────────★── (total: 800-3000ms)
└─────────────────────────────────────────────────┘

MULTI-QUERY PATH:
┌────────────────────────────────────────────────────┐
│ 1. Receive Question:      ★────────────────────── (0ms)
│ 2. Generate Variations:   ───★──────────────────── (200-500ms)
│ 3. Parallel Searches:     ────────────★──────────── (900-3000ms)
│ 4. Deduplicate & Rank:    ─────────────★──────────── (10-50ms)
│ 5. Generate Answer:       ──────────────────★────── (500-2000ms)
│ 6. Return Response:       ───────────────────────★─ (total: 1.6-5.5s)
└────────────────────────────────────────────────────┘

LATENCY COST: +0.8-2.5 seconds
QUALITY GAIN: +20-30% better coverage
PRECISION: Maintained or improved (frequency ranking)
```

## Configuration Impact Matrix

```
                    QUALITY (RECALL)
                          │
                    BETTER  │
                          │
        NUM_VARIATIONS    │
        ┌──────────────────┼──────────────────┐
    5   │    ●●●●●●●●●●●   │  Best coverage   │
        │    ●●●●●●●●●●●   │  Very slow       │
    4   │      ●●●●●●●●    │  Good coverage   │
        │      ●●●●●●●●    │  Slower          │
    3   │        ●●●●●●    │  Balanced        │ ← RECOMMENDED
        │        ●●●●●●    │  Moderate speed  │
    2   │          ●●●●    │  Quick           │
        │          ●●●●    │  Less coverage   │
    1   │            ●●    │  Baseline        │
        └────────────────────┘
        TEMPERATURE: 0.5 (consistent) → 0.9 (creative)

HIGH TEMPERATURE (0.8-1.0):
• More diverse variations
• Better coverage of edge cases
• More expensive (can be less relevant)
• Good for: Complex domains, rare queries

MEDIUM TEMPERATURE (0.6-0.8):
• Balanced variations
• Good coverage, good precision
• Recommended for most cases

LOW TEMPERATURE (0.3-0.5):
• Consistent variations
• Focused on main interpretations
• Good for: Technical docs, exact matches
```

---

These diagrams help visualize:
1. Overall system architecture
2. Multi-query retrieval execution flow
3. Data flowing through the system
4. Component interactions
5. Query processing state transitions
6. Performance trade-offs
7. Configuration impacts

Each provides different insights into how multi-query retrieval integrates with and enhances the existing RAG system.
