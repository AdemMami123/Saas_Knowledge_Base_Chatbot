"""
Embedding generation service using OpenAI API.
Converts text chunks into vector embeddings for semantic search.
"""
from typing import List, Optional
import logging
from openai import AsyncOpenAI
import asyncio

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Generate embeddings using OpenAI's API"""
    
    # OpenAI embedding model
    MODEL = "text-embedding-3-small"
    EMBEDDING_DIMENSION = 1536  # Dimensions for text-embedding-3-small
    
    # Batch processing limits
    MAX_BATCH_SIZE = 100  # OpenAI recommends max 2048, but we use smaller batches
    MAX_TOKENS_PER_REQUEST = 8000  # Approximate token limit per request
    
    def __init__(self, api_key: str):
        """
        Initialize embedding service.
        
        Args:
            api_key: OpenAI API key
        """
        if not api_key:
            raise ValueError("OpenAI API key is required")
        
        self.client = AsyncOpenAI(api_key=api_key)
        self.api_key = api_key
    
    async def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector (list of floats)
            
        Raises:
            Exception: If embedding generation fails
        """
        if not text or not text.strip():
            raise ValueError("Cannot generate embedding for empty text")
        
        try:
            response = await self.client.embeddings.create(
                model=self.MODEL,
                input=text.strip()
            )
            
            embedding = response.data[0].embedding
            logger.info(f"Generated embedding with {len(embedding)} dimensions")
            
            return embedding
            
        except Exception as e:
            logger.error(f"Error generating embedding: {str(e)}")
            raise
    
    async def generate_embeddings_batch(
        self, 
        texts: List[str],
        show_progress: bool = False
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batches.
        
        Args:
            texts: List of texts to embed
            show_progress: Whether to log progress
            
        Returns:
            List of embedding vectors
            
        Raises:
            Exception: If any embedding generation fails
        """
        if not texts:
            return []
        
        # Filter out empty texts
        valid_texts = [t.strip() for t in texts if t and t.strip()]
        
        if not valid_texts:
            logger.warning("No valid texts to embed")
            return []
        
        total_texts = len(valid_texts)
        all_embeddings = []
        
        # Process in batches
        for i in range(0, total_texts, self.MAX_BATCH_SIZE):
            batch = valid_texts[i:i + self.MAX_BATCH_SIZE]
            batch_num = (i // self.MAX_BATCH_SIZE) + 1
            total_batches = (total_texts + self.MAX_BATCH_SIZE - 1) // self.MAX_BATCH_SIZE
            
            if show_progress:
                logger.info(
                    f"Processing batch {batch_num}/{total_batches} "
                    f"({len(batch)} texts)"
                )
            
            try:
                response = await self.client.embeddings.create(
                    model=self.MODEL,
                    input=batch
                )
                
                # Extract embeddings in order
                batch_embeddings = [item.embedding for item in response.data]
                all_embeddings.extend(batch_embeddings)
                
                if show_progress:
                    logger.info(
                        f"Batch {batch_num} complete. "
                        f"Total embeddings: {len(all_embeddings)}/{total_texts}"
                    )
                
            except Exception as e:
                logger.error(f"Error generating embeddings for batch {batch_num}: {str(e)}")
                raise
        
        logger.info(f"Successfully generated {len(all_embeddings)} embeddings")
        return all_embeddings
    
    async def embed_chunks(
        self, 
        chunks: List[dict],
        text_key: str = "text",
        show_progress: bool = True
    ) -> List[dict]:
        """
        Generate embeddings for text chunks and attach them.
        
        Args:
            chunks: List of chunk dictionaries
            text_key: Key in each chunk dict that contains the text
            show_progress: Whether to log progress
            
        Returns:
            List of chunks with 'embedding' field added
            
        Raises:
            Exception: If embedding generation fails
        """
        if not chunks:
            logger.warning("No chunks provided to embed")
            return []
        
        # Extract texts
        texts = []
        for chunk in chunks:
            if text_key not in chunk:
                raise ValueError(f"Chunk missing '{text_key}' key")
            texts.append(chunk[text_key])
        
        # Generate embeddings
        logger.info(f"Generating embeddings for {len(texts)} chunks...")
        embeddings = await self.generate_embeddings_batch(texts, show_progress)
        
        # Attach embeddings to chunks
        embedded_chunks = []
        for chunk, embedding in zip(chunks, embeddings):
            chunk_with_embedding = {
                **chunk,
                "embedding": embedding,
                "embedding_model": self.MODEL,
                "embedding_dimensions": len(embedding)
            }
            embedded_chunks.append(chunk_with_embedding)
        
        logger.info(f"Successfully embedded {len(embedded_chunks)} chunks")
        return embedded_chunks
    
    @staticmethod
    def estimate_tokens(text: str) -> int:
        """
        Rough estimation of tokens in text.
        OpenAI uses ~4 chars per token on average.
        
        Args:
            text: Text to estimate
            
        Returns:
            Estimated token count
        """
        return len(text) // 4
    
    @staticmethod
    def can_batch_fit(texts: List[str], max_tokens: int = MAX_TOKENS_PER_REQUEST) -> bool:
        """
        Check if a batch of texts fits within token limit.
        
        Args:
            texts: Texts to check
            max_tokens: Maximum tokens allowed
            
        Returns:
            True if batch fits, False otherwise
        """
        total_chars = sum(len(t) for t in texts)
        estimated_tokens = EmbeddingService.estimate_tokens(str(total_chars))
        return estimated_tokens <= max_tokens
    
    async def test_connection(self) -> bool:
        """
        Test if OpenAI API connection works.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            await self.generate_embedding("test")
            logger.info("OpenAI API connection test successful")
            return True
        except Exception as e:
            logger.error(f"OpenAI API connection test failed: {str(e)}")
            return False


async def main():
    """Example usage"""
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Error: OPENAI_API_KEY not found in environment")
        return
    
    # Initialize service
    service = EmbeddingService(api_key)
    
    # Test single embedding
    print("\n1. Testing single embedding:")
    text = "This is a test document for embedding generation."
    embedding = await service.generate_embedding(text)
    print(f"Generated embedding with {len(embedding)} dimensions")
    print(f"First 5 values: {embedding[:5]}")
    
    # Test batch embeddings
    print("\n2. Testing batch embeddings:")
    texts = [
        "First document about machine learning.",
        "Second document about natural language processing.",
        "Third document about vector databases."
    ]
    embeddings = await service.generate_embeddings_batch(texts, show_progress=True)
    print(f"Generated {len(embeddings)} embeddings")
    
    # Test chunk embedding
    print("\n3. Testing chunk embedding:")
    chunks = [
        {"text": "Chunk 1 text", "chunk_index": 0},
        {"text": "Chunk 2 text", "chunk_index": 1}
    ]
    embedded_chunks = await service.embed_chunks(chunks)
    print(f"Embedded {len(embedded_chunks)} chunks")
    print(f"Sample chunk keys: {list(embedded_chunks[0].keys())}")


if __name__ == "__main__":
    asyncio.run(main())
