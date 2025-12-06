"""
Document ingestion worker.
Background task that processes uploaded documents:
1. Extract text from file
2. Split into chunks
3. Generate embeddings
4. Store in database with pgvector
"""
import os
import logging
from typing import Optional
from datetime import datetime
from uuid import UUID
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Document, DocumentChunk, Embedding, DocumentStatus
from app.services.document_processor import DocumentProcessor, DocumentProcessorError
from app.services.text_chunker import TextChunker
from app.services.embeddings import EmbeddingService
from app.core.config import settings

logger = logging.getLogger(__name__)


class IngestionWorker:
    """Process documents and store chunks with embeddings"""
    
    def __init__(self, db: AsyncSession):
        """
        Initialize ingestion worker.
        
        Args:
            db: Database session
        """
        self.db = db
        self.document_processor = DocumentProcessor()
        self.text_chunker = TextChunker(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP
        )
        self.embedding_service = EmbeddingService(api_key=settings.OPENAI_API_KEY)
    
    async def process_document(self, document_id: str) -> bool:
        """
        Process a single document through the full ingestion pipeline.
        
        Args:
            document_id: ID of document to process (UUID string)
            
        Returns:
            True if successful, False otherwise
        """
        logger.info(f"Starting ingestion for document {document_id}")
        
        try:
            # Convert string to UUID
            doc_uuid = UUID(document_id)
            
            # 1. Get document from database
            document = await self._get_document(doc_uuid)
            if not document:
                logger.error(f"Document {document_id} not found")
                return False
            
            # Update status to processing
            await self._update_document_status(doc_uuid, DocumentStatus.PROCESSING)
            
            # 2. Extract text from file
            logger.info(f"Extracting text from {document.storage_path}")
            try:
                text, char_count = self.document_processor.extract_text(document.storage_path)
            except DocumentProcessorError as e:
                await self._mark_document_failed(doc_uuid, str(e))
                return False
            
            # 3. Chunk the text
            logger.info(f"Chunking text ({char_count} characters)")
            chunks = self.text_chunker.chunk_text(
                text,
                metadata={
                    "document_id": str(doc_uuid),
                    "tenant_id": str(document.tenant_id),
                    "document_title": document.title,
                    "document_type": document.type
                }
            )
            
            if not chunks:
                await self._mark_document_failed(doc_uuid, "No chunks generated from text")
                return False
            
            logger.info(f"Generated {len(chunks)} chunks")
            
            # 4. Skip embeddings for now (no OpenAI API key configured)
            logger.info("Skipping embedding generation (not configured)")
            for i, chunk in enumerate(chunks):
                chunk["embedding"] = None  # No embedding yet
                chunk["embedding_model"] = None
            
            # 5. Store chunks in database (without embeddings for now)
            logger.info("Storing chunks in database")
            try:
                await self._store_chunks(chunks, doc_uuid, skip_embeddings=True)
            except Exception as e:
                await self._mark_document_failed(doc_uuid, f"Database storage failed: {str(e)}")
                return False
            
            # 6. Update document status to ready
            await self._update_document_status(
                doc_uuid,
                DocumentStatus.COMPLETED,
                chunk_count=len(chunks)
            )
            
            logger.info(
                f"Successfully processed document {document_id}: "
                f"{len(chunks)} chunks stored"
            )
            return True
            
        except Exception as e:
            logger.error(f"Unexpected error processing document {document_id}: {str(e)}")
            await self._mark_document_failed(doc_uuid, f"Unexpected error: {str(e)}")
            return False
    
    async def _get_document(self, document_id: UUID) -> Optional[Document]:
        """Fetch document from database"""
        result = await self.db.execute(
            select(Document).where(Document.id == document_id)
        )
        return result.scalar_one_or_none()
    
    async def _update_document_status(
        self,
        document_id: UUID,
        status: DocumentStatus,
        chunk_count: Optional[int] = None,
        error_message: Optional[str] = None
    ):
        """Update document status in database"""
        update_data = {
            "status": status.value,  # Store as string value
            "updated_at": datetime.utcnow()
        }
        
        if chunk_count is not None:
            update_data["chunk_count"] = chunk_count
        
        if error_message is not None:
            update_data["error_message"] = error_message
        
        await self.db.execute(
            update(Document)
            .where(Document.id == document_id)
            .values(**update_data)
        )
        await self.db.commit()
        
        logger.info(f"Document {document_id} status updated to '{status.value}'")
    
    async def _mark_document_failed(self, document_id: UUID, error_message: str):
        """Mark document as failed with error message"""
        logger.error(f"Document {document_id} failed: {error_message}")
        await self._update_document_status(
            document_id,
            DocumentStatus.FAILED,
            error_message=error_message[:500]  # Limit error message length
        )
    
    async def _store_chunks(self, chunks: list[dict], document_id: UUID, skip_embeddings: bool = False):
        """Store chunks with optional embeddings in database"""
        chunk_objects = []
        
        for chunk in chunks:
            # Create chunk
            chunk_obj = DocumentChunk(
                document_id=document_id,
                tenant_id=UUID(chunk["tenant_id"]),
                chunk_index=chunk["chunk_index"],
                content=chunk["text"],
                chunk_metadata={
                    "char_count": chunk["char_count"],
                    "start_char": chunk["start_char"],
                    "end_char": chunk["end_char"],
                    "document_title": chunk.get("document_title"),
                    "document_type": chunk.get("document_type")
                }
            )
            chunk_objects.append(chunk_obj)
        
        # Bulk insert chunks
        self.db.add_all(chunk_objects)
        await self.db.flush()  # Flush to get IDs
        
        # Create embeddings only if not skipped
        if not skip_embeddings:
            embedding_objects = []
            for chunk, chunk_obj in zip(chunks, chunk_objects):
                if chunk.get("embedding") is not None:
                    embedding_obj = Embedding(
                        chunk_id=chunk_obj.id,
                        embedding=chunk["embedding"],  # pgvector handles list of floats
                        model_name=chunk.get("embedding_model", "text-embedding-3-small")
                    )
                    embedding_objects.append(embedding_obj)
            
            # Bulk insert embeddings if any
            if embedding_objects:
                self.db.add_all(embedding_objects)
                await self.db.commit()
                logger.info(f"Stored {len(chunk_objects)} chunks and {len(embedding_objects)} embeddings in database")
            else:
                await self.db.commit()
                logger.info(f"Stored {len(chunk_objects)} chunks (no embeddings)")
        else:
            await self.db.commit()
            logger.info(f"Stored {len(chunk_objects)} chunks (embeddings skipped)")
    
    async def reprocess_document(self, document_id: str) -> bool:
        """
        Reprocess a document (delete existing chunks and re-ingest).
        
        Args:
            document_id: ID of document to reprocess (UUID string)
            
        Returns:
            True if successful, False otherwise
        """
        logger.info(f"Reprocessing document {document_id}")
        
        doc_uuid = UUID(document_id)
        
        # Delete existing chunks
        await self.db.execute(
            DocumentChunk.__table__.delete().where(
                DocumentChunk.document_id == doc_uuid
            )
        )
        await self.db.commit()
        
        # Reset document status
        await self._update_document_status(
            doc_uuid,
            DocumentStatus.PENDING,
            chunk_count=0,
            error_message=None
        )
        
        # Process again
        return await self.process_document(document_id)
    
    async def process_pending_documents(self, tenant_id: Optional[int] = None) -> dict:
        """
        Process all pending documents (useful for batch processing).
        
        Args:
            tenant_id: Optional tenant ID to filter by
            
        Returns:
            Dictionary with processing statistics
        """
        # Build query
        query = select(Document).where(Document.status == DocumentStatus.PENDING.value)
        if tenant_id:
            query = query.where(Document.tenant_id == tenant_id)
        
        result = await self.db.execute(query)
        pending_docs = result.scalars().all()
        
        if not pending_docs:
            logger.info("No pending documents to process")
            return {"total": 0, "successful": 0, "failed": 0}
        
        logger.info(f"Processing {len(pending_docs)} pending documents")
        
        stats = {"total": len(pending_docs), "successful": 0, "failed": 0}
        
        for doc in pending_docs:
            success = await self.process_document(doc.id)
            if success:
                stats["successful"] += 1
            else:
                stats["failed"] += 1
        
        logger.info(
            f"Batch processing complete: {stats['successful']} successful, "
            f"{stats['failed']} failed"
        )
        
        return stats


async def process_document_task(document_id: str, db: AsyncSession):
    """
    Standalone task function to process a document.
    Can be called from API endpoints or background task queue.
    
    Args:
        document_id: ID of document to process (UUID string)
        db: Database session
    """
    worker = IngestionWorker(db)
    return await worker.process_document(document_id)
