"""
Advanced RAG service with streaming, re-ranking, and hybrid search.
"""
import logging
from typing import List, Dict, Any, Optional, AsyncIterator
from uuid import UUID
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import DocumentChunk, Document
from app.services.embeddings_enhanced import EmbeddingService

logger = logging.getLogger(__name__)


class HybridSearchService:
    """
    Hybrid search combining keyword matching and vector similarity.
    Falls back to keyword search when embeddings aren't available.
    """
    
    def __init__(self, db: AsyncSession, tenant_id: UUID):
        self.db = db
        self.tenant_id = tenant_id
        self.embedding_service = EmbeddingService()
    
    async def hybrid_search(
        self,
        query: str,
        k: int = 10,
        document_ids: Optional[List[UUID]] = None,
        vector_weight: float = 0.7,
        keyword_weight: float = 0.3
    ) -> List[Dict[str, Any]]:
        """
        Perform hybrid search combining vector and keyword search.
        
        Args:
            query: Search query
            k: Number of results to return
            document_ids: Optional filter by documents
            vector_weight: Weight for vector similarity (0-1)
            keyword_weight: Weight for keyword matching (0-1)
            
        Returns:
            List of chunks with combined scores
        """
        # Check if embeddings are available
        if self.embedding_service.is_configured():
            # Try vector search first
            vector_results = await self._vector_search(query, k * 2, document_ids)
            keyword_results = await self._keyword_search(query, k * 2, document_ids)
            
            # Combine and re-rank
            combined = self._combine_results(
                vector_results,
                keyword_results,
                vector_weight,
                keyword_weight
            )
            return combined[:k]
        else:
            # Fall back to keyword search only
            return await self._keyword_search(query, k, document_ids)
    
    async def _vector_search(
        self,
        query: str,
        k: int,
        document_ids: Optional[List[UUID]] = None
    ) -> List[Dict[str, Any]]:
        """Perform vector similarity search using pgvector"""
        try:
            # Generate query embedding
            query_embedding = await self.embedding_service.generate_embedding(query)
            if not query_embedding:
                return []
            
            # Build vector search query
            from app.db.models import Embedding
            
            query_stmt = (
                select(
                    DocumentChunk,
                    Document.title.label("document_title"),
                    Document.type.label("document_type"),
                    # Calculate cosine similarity
                    (1 - Embedding.embedding.cosine_distance(query_embedding)).label("similarity")
                )
                .join(Embedding, DocumentChunk.id == Embedding.chunk_id)
                .join(Document, DocumentChunk.document_id == Document.id)
                .where(
                    and_(
                        DocumentChunk.tenant_id == self.tenant_id,
                        Document.status == "completed"
                    )
                )
            )
            
            if document_ids:
                query_stmt = query_stmt.where(DocumentChunk.document_id.in_(document_ids))
            
            query_stmt = query_stmt.order_by(
                (1 - Embedding.embedding.cosine_distance(query_embedding)).desc()
            ).limit(k)
            
            result = await self.db.execute(query_stmt)
            rows = result.all()
            
            return [
                {
                    "chunk_id": str(row.DocumentChunk.id),
                    "content": row.DocumentChunk.content,
                    "chunk_index": row.DocumentChunk.chunk_index,
                    "metadata": row.DocumentChunk.chunk_metadata or {},
                    "document_id": str(row.DocumentChunk.document_id),
                    "document_title": row.document_title,
                    "document_type": row.document_type,
                    "similarity": float(row.similarity),
                    "score_type": "vector"
                }
                for row in rows
            ]
            
        except Exception as e:
            logger.error(f"Vector search error: {str(e)}")
            return []
    
    async def _keyword_search(
        self,
        query: str,
        k: int,
        document_ids: Optional[List[UUID]] = None
    ) -> List[Dict[str, Any]]:
        """Perform keyword-based text search"""
        try:
            query_stmt = (
                select(
                    DocumentChunk.id,
                    DocumentChunk.content,
                    DocumentChunk.chunk_index,
                    DocumentChunk.chunk_metadata,
                    DocumentChunk.document_id,
                    Document.title.label("document_title"),
                    Document.type.label("document_type")
                )
                .join(Document, DocumentChunk.document_id == Document.id)
                .where(
                    and_(
                        DocumentChunk.tenant_id == self.tenant_id,
                        Document.status == "completed"
                    )
                )
            )
            
            if document_ids:
                query_stmt = query_stmt.where(DocumentChunk.document_id.in_(document_ids))
            
            # Extract keywords and search
            keywords = [kw.lower() for kw in query.split() if len(kw) > 3]
            if keywords:
                # Use PostgreSQL full-text search or simple LIKE
                conditions = []
                for keyword in keywords[:5]:  # Limit to first 5 keywords
                    conditions.append(func.lower(DocumentChunk.content).contains(keyword))
                
                if conditions:
                    query_stmt = query_stmt.where(or_(*conditions))
            
            query_stmt = query_stmt.limit(k)
            
            result = await self.db.execute(query_stmt)
            rows = result.all()
            
            # Calculate simple relevance score based on keyword matches
            results = []
            for row in rows:
                content_lower = row.content.lower()
                matches = sum(1 for kw in keywords if kw in content_lower)
                relevance = matches / len(keywords) if keywords else 0.5
                
                results.append({
                    "chunk_id": str(row.id),
                    "content": row.content,
                    "chunk_index": row.chunk_index,
                    "metadata": row.chunk_metadata or {},
                    "document_id": str(row.document_id),
                    "document_title": row.document_title,
                    "document_type": row.document_type,
                    "similarity": relevance,
                    "score_type": "keyword"
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Keyword search error: {str(e)}")
            return []
    
    def _combine_results(
        self,
        vector_results: List[Dict[str, Any]],
        keyword_results: List[Dict[str, Any]],
        vector_weight: float,
        keyword_weight: float
    ) -> List[Dict[str, Any]]:
        """
        Combine and re-rank results from vector and keyword search.
        Uses Reciprocal Rank Fusion (RRF) algorithm.
        """
        # Create a map of chunk_id to combined score
        chunk_scores = {}
        
        # Add vector search results
        for rank, result in enumerate(vector_results, 1):
            chunk_id = result["chunk_id"]
            rrf_score = vector_weight / (60 + rank)  # RRF with k=60
            chunk_scores[chunk_id] = {
                "result": result,
                "score": rrf_score
            }
        
        # Add keyword search results
        for rank, result in enumerate(keyword_results, 1):
            chunk_id = result["chunk_id"]
            rrf_score = keyword_weight / (60 + rank)
            
            if chunk_id in chunk_scores:
                chunk_scores[chunk_id]["score"] += rrf_score
            else:
                chunk_scores[chunk_id] = {
                    "result": result,
                    "score": rrf_score
                }
        
        # Sort by combined score
        sorted_results = sorted(
            chunk_scores.values(),
            key=lambda x: x["score"],
            reverse=True
        )
        
        # Update similarity scores with combined scores
        for item in sorted_results:
            item["result"]["similarity"] = item["score"]
            item["result"]["score_type"] = "hybrid"
        
        return [item["result"] for item in sorted_results]


class StreamingRAGService:
    """
    RAG service with streaming support for real-time responses.
    """
    
    def __init__(self, llm, system_prompt: str):
        self.llm = llm
        self.system_prompt = system_prompt
    
    async def stream_answer(
        self,
        question: str,
        context_chunks: List[Dict[str, Any]],
        conversation_history: List[Dict[str, str]]
    ) -> AsyncIterator[str]:
        """
        Stream AI response token by token.
        
        Args:
            question: User's question
            context_chunks: Retrieved document chunks
            conversation_history: Previous messages
            
        Yields:
            Response tokens as they're generated
        """
        # Format context
        context_text = "\n\n".join([
            f"[From: {chunk['document_title']}]\n{chunk['content']}"
            for chunk in context_chunks
        ])
        
        # Format history
        history_text = "\n".join([
            f"{msg['role'].title()}: {msg['content']}"
            for msg in conversation_history[-5:]
        ])
        
        # Create prompt
        prompt = self.system_prompt.format(
            context=context_text or "No relevant context found.",
            chat_history=history_text or "No previous conversation.",
            question=question
        )
        
        # Stream response
        try:
            async for chunk in self.llm.astream([HumanMessage(content=prompt)]):
                if hasattr(chunk, 'content') and chunk.content:
                    yield chunk.content
        except Exception as e:
            logger.error(f"Streaming error: {str(e)}")
            yield f"\n\nError generating response: {str(e)}"


class QueryReformulationService:
    """
    Service to improve user queries for better retrieval.
    """
    
    def __init__(self, llm):
        self.llm = llm
    
    async def reformulate_query(
        self,
        original_query: str,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """
        Reformulate user query to be more specific and search-friendly.
        
        Args:
            original_query: User's original question
            conversation_history: Previous conversation context
            
        Returns:
            Reformulated query
        """
        if not conversation_history or len(conversation_history) == 0:
            # No context, return original
            return original_query
        
        # Build context from recent messages
        context = "\n".join([
            f"{msg['role']}: {msg['content']}"
            for msg in conversation_history[-3:]
        ])
        
        prompt = f"""Given this conversation context:
{context}

The user asks: "{original_query}"

Reformulate this question to be more specific and standalone, incorporating relevant context from the conversation. 
Return ONLY the reformulated question, nothing else.

Reformulated question:"""
        
        try:
            response = await self.llm.ainvoke([HumanMessage(content=prompt)])
            reformulated = response.content.strip()
            logger.info(f"Query reformulated: '{original_query}' -> '{reformulated}'")
            return reformulated
        except Exception as e:
            logger.error(f"Query reformulation error: {str(e)}")
            return original_query
