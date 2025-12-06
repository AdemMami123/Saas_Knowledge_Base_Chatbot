"""
Enhanced embedding service with OpenAI support.
Generates vector embeddings for text chunks to enable semantic search.
"""
import logging
from typing import List, Optional
import asyncio
from openai import AsyncOpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Service for generating text embeddings"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize embedding service.
        
        Args:
            api_key: OpenAI API key (uses settings.OPENAI_API_KEY if not provided)
        """
        self.api_key = api_key or settings.OPENAI_API_KEY
        if not self.api_key or self.api_key == "sk-your-openai-api-key":
            logger.warning("OpenAI API key not configured. Embeddings will be skipped.")
            self.client = None
        else:
            self.client = AsyncOpenAI(api_key=self.api_key)
        
        self.model = settings.EMBEDDING_MODEL
        self.embedding_dimension = 1536  # text-embedding-3-small dimension
    
    async def generate_embedding(self, text: str) -> Optional[List[float]]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
            
        Returns:
            List of floats representing the embedding vector, or None if API key not configured
        """
        if not self.client:
            return None
        
        try:
            response = await self.client.embeddings.create(
                model=self.model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Error generating embedding: {str(e)}")
            return None
    
    async def generate_embeddings_batch(
        self, 
        texts: List[str],
        batch_size: int = 100
    ) -> List[Optional[List[float]]]:
        """
        Generate embeddings for multiple texts in batches.
        
        Args:
            texts: List of texts to embed
            batch_size: Number of texts to process per API call
            
        Returns:
            List of embedding vectors (same length as input texts)
        """
        if not self.client:
            return [None] * len(texts)
        
        embeddings = []
        
        # Process in batches to avoid rate limits
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            
            try:
                response = await self.client.embeddings.create(
                    model=self.model,
                    input=batch
                )
                
                batch_embeddings = [item.embedding for item in response.data]
                embeddings.extend(batch_embeddings)
                
                # Small delay to avoid rate limiting
                if i + batch_size < len(texts):
                    await asyncio.sleep(0.1)
                    
            except Exception as e:
                logger.error(f"Error generating batch embeddings: {str(e)}")
                # Add None for failed embeddings
                embeddings.extend([None] * len(batch))
        
        return embeddings
    
    def is_configured(self) -> bool:
        """Check if embedding service is properly configured"""
        return self.client is not None
