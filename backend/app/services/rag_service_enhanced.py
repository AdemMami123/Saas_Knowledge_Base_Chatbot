"""
Enhanced RAG Service with Multi-Query Retrieval Integration

Extends the base RAG service to include multi-query retrieval for improved
document coverage and accuracy. Can be used as a drop-in replacement for
the standard RAG service.
"""

import logging
from typing import List, Dict, Any, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.rag_service import RAGService as BaseRAGService
from app.services.multi_query_retrieval import MultiQueryRetrieval
from app.services.rag_advanced import HybridSearchService
from app.core.config import settings

logger = logging.getLogger(__name__)


class EnhancedRAGService(BaseRAGService):
    """
    Enhanced RAG service with multi-query retrieval capabilities.
    
    Extends base RAGService to:
    - Generate query variations for better coverage
    - Retrieve results from all variations
    - Deduplicate and rank results intelligently
    - Provide retrieval statistics
    """

    def __init__(self, db: AsyncSession, tenant_id: UUID):
        """
        Initialize enhanced RAG service.

        Args:
            db: Database session
            tenant_id: Current tenant ID for isolation
        """
        super().__init__(db, tenant_id)
        
        # Initialize multi-query retrieval
        self.hybrid_search = HybridSearchService(db, tenant_id)
        self.multi_query = MultiQueryRetrieval(
            db=db,
            tenant_id=tenant_id,
            hybrid_search=self.hybrid_search,
            num_variations=settings.MULTI_QUERY_NUM_VARIATIONS,
            temperature=settings.MULTI_QUERY_TEMPERATURE,
        )
        
        # Track if multi-query is enabled
        self.multi_query_enabled = settings.MULTI_QUERY_ENABLED

    async def retrieve_relevant_chunks(
        self,
        query: str,
        k: int = 5,
        document_ids: Optional[List[UUID]] = None,
        similarity_threshold: float = 0.7,
        use_multi_query: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant document chunks with optional multi-query retrieval.

        If enabled, generates query variations and retrieves from all variations
        for better coverage. Falls back to single query if needed.

        Args:
            query: User's question
            k: Number of chunks to retrieve
            document_ids: Optional filter by specific document IDs
            similarity_threshold: Minimum similarity score (0-1)
            use_multi_query: Use multi-query retrieval (if enabled in config)

        Returns:
            List of chunk dictionaries with content, metadata, and similarity scores
        """
        # Use multi-query if enabled and requested
        if self.multi_query_enabled and use_multi_query:
            try:
                logger.info("Using multi-query retrieval for better coverage")
                
                chunks = await self.multi_query.multi_query_retrieve(
                    original_query=query,
                    k=k,
                    document_ids=document_ids,
                    vector_weight=settings.HYBRID_SEARCH_VECTOR_WEIGHT,
                    keyword_weight=settings.HYBRID_SEARCH_KEYWORD_WEIGHT,
                )

                # Convert to expected format
                return self._chunks_to_dicts(chunks)
                
            except Exception as e:
                logger.warning(
                    f"Multi-query retrieval failed, falling back to hybrid search: {e}"
                )
                # Fall through to hybrid search

        # Default: use hybrid search
        try:
            chunks = await self.hybrid_search.hybrid_search(
                query=query,
                k=k,
                document_ids=document_ids,
                vector_weight=settings.HYBRID_SEARCH_VECTOR_WEIGHT,
                keyword_weight=settings.HYBRID_SEARCH_KEYWORD_WEIGHT,
            )
            return self._chunks_to_dicts(chunks)
            
        except Exception as e:
            logger.error(f"Hybrid search failed: {str(e)}")
            # Fall back to basic retrieval from parent class
            return await super().retrieve_relevant_chunks(
                query=query,
                k=k,
                document_ids=document_ids,
                similarity_threshold=similarity_threshold,
            )

    def _chunks_to_dicts(self, chunks: List) -> List[Dict[str, Any]]:
        """
        Convert DocumentChunk objects to dictionary format.
        
        Preserves multi-query metadata like frequency rank and combined score.
        """
        result = []
        for chunk in chunks:
            chunk_dict = {
                "id": str(chunk.id),
                "content": chunk.content,
                "chunk_index": getattr(chunk, "chunk_index", None),
                "chunk_metadata": getattr(chunk, "chunk_metadata", {}),
                "document_id": str(chunk.document_id),
                "document_title": getattr(chunk, "document_title", "Unknown"),
                "similarity_score": getattr(chunk, "relevance_score", 0.5),
            }
            
            # Include multi-query metadata if available
            if hasattr(chunk, "frequency_rank"):
                chunk_dict["frequency_rank"] = round(chunk.frequency_rank, 3)
                chunk_dict["frequency_count"] = getattr(chunk, "frequency_count", 0)
            
            if hasattr(chunk, "combined_relevance_score"):
                chunk_dict["combined_relevance_score"] = round(
                    chunk.combined_relevance_score, 3
                )
            
            result.append(chunk_dict)
        
        return result

    async def chat_with_stats(
        self,
        question: str,
        conversation_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        document_ids: Optional[List[UUID]] = None,
        use_multi_query: bool = True,
    ) -> Dict[str, Any]:
        """
        Chat with retrieval statistics for debugging/monitoring.

        Returns standard chat response plus retrieval statistics.

        Args:
            question: User's question
            conversation_id: Optional conversation ID
            user_id: Current user ID
            document_ids: Optional document filter
            use_multi_query: Enable multi-query retrieval

        Returns:
            Dictionary with answer, sources, stats, etc.
        """
        try:
            # Get basic chat response
            result = await self.chat(
                question=question,
                conversation_id=conversation_id,
                user_id=user_id,
                document_ids=document_ids,
            )

            # Get retrieval statistics if multi-query was used
            if self.multi_query_enabled and use_multi_query:
                try:
                    # Note: This requires a refactored chat method that returns chunks
                    # For now, we'll add stats metadata to the result
                    result["multi_query_enabled"] = True
                    result["num_variations"] = self.multi_query.num_variations
                except Exception as e:
                    logger.warning(f"Could not generate retrieval stats: {e}")
                    result["multi_query_enabled"] = False

            return result

        except Exception as e:
            logger.error(f"Error in chat_with_stats: {str(e)}")
            raise

    async def get_retrieval_debug_info(
        self, question: str, document_ids: Optional[List[UUID]] = None
    ) -> Dict[str, Any]:
        """
        Get detailed debug information about retrieval process.

        Useful for understanding why certain results were retrieved.

        Args:
            question: Query to analyze
            document_ids: Optional document filter

        Returns:
            Dictionary with query variations, results, and ranking info
        """
        try:
            stats = await self.multi_query.get_retrieval_stats(
                original_query=question,
                results=await self.multi_query.multi_query_retrieve(
                    original_query=question,
                    k=10,
                    document_ids=document_ids,
                ),
            )
            return stats
        except Exception as e:
            logger.error(f"Error generating debug info: {str(e)}")
            return {
                "error": str(e),
                "original_query": question,
            }
