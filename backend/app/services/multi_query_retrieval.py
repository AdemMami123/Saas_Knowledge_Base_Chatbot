"""
Multi-Query Retrieval Service

Implements multi-query retrieval to improve document retrieval coverage and accuracy.
Generates query variations using LLM and retrieves results for all variations,
then deduplicates and ranks results by frequency and relevance.

Features:
- Generate 3-5 query variations from original question
- Retrieve results for each variation using hybrid search
- Deduplicate chunks across variations
- Rank by frequency and relevance scores
- Configurable temperature and number of variations
"""

import logging
from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
import json

from app.core.config import settings
from app.schemas.document import DocumentChunk
from app.services.rag_advanced import HybridSearchService
from app.utils.llm_utils import get_gemini_client

logger = logging.getLogger(__name__)


class MultiQueryRetrieval:
    """
    Generate query variations and retrieve results from all variations
    for comprehensive document coverage.
    """

    def __init__(
        self,
        db: AsyncSession,
        tenant_id: UUID,
        hybrid_search: Optional[HybridSearchService] = None,
        num_variations: int = 3,
        temperature: float = 0.7,
    ):
        """
        Initialize multi-query retrieval service.

        Args:
            db: Database session
            tenant_id: Tenant UUID
            hybrid_search: HybridSearchService instance (optional)
            num_variations: Number of query variations to generate (1-5)
            temperature: LLM temperature for variation generation (0.0-1.0)
        """
        self.db = db
        self.tenant_id = tenant_id
        self.hybrid_search = hybrid_search or HybridSearchService(db, tenant_id)
        self.num_variations = max(1, min(5, num_variations))  # Clamp to 1-5
        self.temperature = max(0.0, min(1.0, temperature))  # Clamp to 0.0-1.0
        self.client = get_gemini_client()

    async def generate_query_variations(self, original_query: str) -> List[str]:
        """
        Generate query variations using LLM to improve retrieval coverage.

        Uses prompt engineering to generate diverse, semantically similar
        variations of the original query. Each variation targets different
        aspects or phrasings that might match different documents.

        Args:
            original_query: Original user question

        Returns:
            List of query variations (includes original as first item)

        Raises:
            ValueError: If query is empty
            RuntimeError: If LLM fails to generate variations
        """
        if not original_query or not original_query.strip():
            raise ValueError("Original query cannot be empty")

        if not self.client:
            logger.warning("Gemini client not configured, returning original query only")
            return [original_query]

        try:
            prompt = self._build_variation_prompt(original_query)

            response = self.client.generate_content(
                prompt,
                generation_config={
                    "temperature": self.temperature,
                    "top_k": 40,
                    "top_p": 0.95,
                    "max_output_tokens": 500,
                },
            )

            if not response.text:
                logger.warning("LLM returned empty response, using original query")
                return [original_query]

            variations = self._parse_variations(response.text)

            # Ensure original is first, add if not present
            variations_list = [original_query] + variations
            # Deduplicate while preserving order
            seen = set()
            unique_variations = []
            for q in variations_list:
                q_lower = q.lower().strip()
                if q_lower not in seen:
                    seen.add(q_lower)
                    unique_variations.append(q.strip())

            logger.info(
                f"Generated {len(unique_variations)} unique query variations from original"
            )
            return unique_variations

        except Exception as e:
            logger.error(f"Failed to generate query variations: {str(e)}")
            # Graceful fallback: return original query
            return [original_query]

    async def multi_query_retrieve(
        self,
        original_query: str,
        k: int = 5,
        document_ids: Optional[List[UUID]] = None,
        vector_weight: float = 0.7,
        keyword_weight: float = 0.3,
    ) -> List[DocumentChunk]:
        """
        Retrieve documents using multiple query variations.

        Generates query variations, retrieves results for each, deduplicates,
        and ranks by frequency and relevance.

        Args:
            original_query: Original user question
            k: Number of top results to return
            document_ids: Optional list of document IDs to filter by
            vector_weight: Weight for vector search in hybrid search
            keyword_weight: Weight for keyword search in hybrid search

        Returns:
            List of unique DocumentChunk objects, ranked by frequency and score

        Raises:
            ValueError: If query is empty
        """
        if not original_query or not original_query.strip():
            raise ValueError("Query cannot be empty")

        try:
            # Generate variations
            query_variations = await self.generate_query_variations(original_query)
            logger.info(f"Using {len(query_variations)} query variations for retrieval")

            # Retrieve results for each variation
            all_results = {}  # chunk_id -> (chunk, scores_list)

            for variation in query_variations:
                try:
                    results = await self.hybrid_search.hybrid_search(
                        query=variation,
                        k=k * 2,  # Get more results per query to account for dedup
                        document_ids=document_ids,
                        vector_weight=vector_weight,
                        keyword_weight=keyword_weight,
                    )

                    for chunk in results:
                        chunk_id = str(chunk.id)
                        if chunk_id not in all_results:
                            all_results[chunk_id] = {"chunk": chunk, "scores": []}
                        # Store relevance score
                        score = (
                            getattr(chunk, "relevance_score", 0.0)
                            or getattr(chunk, "score", 0.0)
                            or 0.5
                        )
                        all_results[chunk_id]["scores"].append(score)

                except Exception as e:
                    logger.warning(f"Failed to retrieve for variation '{variation}': {e}")
                    continue

            if not all_results:
                logger.warning("No results found from any query variation")
                return []

            # Rank results by frequency and average score
            ranked_results = self._rank_multi_query_results(all_results)

            # Return top k
            return ranked_results[:k]

        except Exception as e:
            logger.error(f"Multi-query retrieval failed: {str(e)}")
            # Fallback to single query
            logger.info("Falling back to single query retrieval")
            try:
                return await self.hybrid_search.hybrid_search(
                    query=original_query,
                    k=k,
                    document_ids=document_ids,
                    vector_weight=vector_weight,
                    keyword_weight=keyword_weight,
                )
            except Exception as fallback_error:
                logger.error(f"Fallback retrieval also failed: {str(fallback_error)}")
                return []

    def _build_variation_prompt(self, query: str) -> str:
        """Build prompt for generating query variations."""
        num = self.num_variations
        return f"""Generate {num} different ways to ask the following question. 
The variations should:
1. Use different wording but preserve the original meaning
2. Target different aspects of the topic
3. Be natural and grammatically correct
4. Be suitable for document retrieval

Original question: "{query}"

Format your response as a JSON object with a "variations" key containing an array of strings.
Example format:
{{"variations": ["variation 1", "variation 2", "variation 3"]}}

Return ONLY the JSON object, no additional text."""

    def _parse_variations(self, response: str) -> List[str]:
        """
        Parse LLM response to extract query variations.

        Handles both JSON and plain text responses.
        """
        response = response.strip()

        # Try JSON parsing first
        if response.startswith("{"):
            try:
                data = json.loads(response)
                if isinstance(data.get("variations"), list):
                    return [v.strip() for v in data["variations"] if v.strip()]
            except json.JSONDecodeError:
                logger.warning("Failed to parse JSON response, falling back to line parsing")

        # Fallback: parse as newline-separated variations
        lines = response.split("\n")
        variations = []
        for line in lines:
            line = line.strip()
            # Remove common prefixes
            for prefix in ["- ", "* ", "• ", "1. ", "2. ", "3. ", "4. ", "5. "]:
                if line.startswith(prefix):
                    line = line[len(prefix) :]
            # Remove quotes if present
            if line.startswith('"') and line.endswith('"'):
                line = line[1:-1]
            if line.startswith("'") and line.endswith("'"):
                line = line[1:-1]

            if line and not line.startswith("{") and not line.startswith("["):
                variations.append(line)

        return variations

    def _rank_multi_query_results(
        self, results_dict: dict
    ) -> List[DocumentChunk]:
        """
        Rank results by:
        1. Frequency (how many query variations returned this chunk)
        2. Average relevance score

        Args:
            results_dict: Dict of {chunk_id: {"chunk": chunk, "scores": [score1, score2, ...]}}

        Returns:
            Sorted list of DocumentChunk objects
        """
        ranked = []

        for chunk_id, data in results_dict.items():
            chunk = data["chunk"]
            scores = data["scores"]

            # Calculate frequency rank (0-1, where 1 = all variations returned it)
            frequency = len(scores) / self.num_variations

            # Calculate average score
            avg_score = sum(scores) / len(scores) if scores else 0.0

            # Combined ranking: 60% frequency + 40% score
            combined_score = (frequency * 0.6) + (avg_score * 0.4)

            # Store combined score on chunk for transparency
            chunk.combined_relevance_score = combined_score
            chunk.frequency_rank = frequency
            chunk.frequency_count = len(scores)

            ranked.append((chunk, combined_score))

        # Sort by combined score (descending)
        ranked.sort(key=lambda x: x[1], reverse=True)

        # Return just the chunks
        return [chunk for chunk, _ in ranked]

    async def get_retrieval_stats(
        self, original_query: str, results: List[DocumentChunk]
    ) -> dict:
        """
        Generate statistics about the multi-query retrieval process.

        Useful for debugging and monitoring retrieval quality.

        Args:
            original_query: Original query used
            results: Results from multi-query retrieval

        Returns:
            Dictionary with retrieval statistics
        """
        variations = await self.generate_query_variations(original_query)

        stats = {
            "original_query": original_query,
            "num_variations": len(variations),
            "variations": variations,
            "results_count": len(results),
            "results": [
                {
                    "document_id": str(r.document_id),
                    "chunk_id": str(r.id),
                    "frequency": getattr(r, "frequency_count", 0),
                    "frequency_rank": round(getattr(r, "frequency_rank", 0.0), 3),
                    "combined_score": round(
                        getattr(r, "combined_relevance_score", 0.0), 3
                    ),
                    "preview": r.content[:100] + "..."
                    if len(r.content) > 100
                    else r.content,
                }
                for r in results
            ],
        }

        return stats
