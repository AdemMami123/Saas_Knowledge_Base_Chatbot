"""
RAG (Retrieval Augmented Generation) service.
Uses LangChain + PGVector for document retrieval and Google Gemini for generation.
"""
import logging
from typing import List, Dict, Any, Optional, Tuple
from uuid import UUID
from datetime import datetime
from sqlalchemy import select, func, and_, text
from sqlalchemy.ext.asyncio import AsyncSession
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from app.db.models import (
    DocumentChunk, Embedding, Document, Message, 
    Conversation, UsageEvent, Tenant, Plan
)
from app.core.config import settings

logger = logging.getLogger(__name__)


class RAGService:
    """RAG service for retrieving context and generating answers"""
    
    def __init__(self, db: AsyncSession, tenant_id: UUID):
        """
        Initialize RAG service.
        
        Args:
            db: Database session
            tenant_id: Current tenant ID for isolation
        """
        self.db = db
        self.tenant_id = tenant_id
        
        # Initialize Gemini LLM
        self.llm = ChatGoogleGenerativeAI(
            model=settings.LLM_MODEL,
            google_api_key=settings.GOOGLE_API_KEY,
            temperature=0.7,
            convert_system_message_to_human=True  # Gemini doesn't support system messages directly
        )
        
        # Define system prompt
        self.system_prompt = """You are a helpful AI assistant for a document-based knowledge system. 
Your role is to answer questions based on the provided document context.

IMPORTANT GUIDELINES:
- Use the provided context from documents to answer questions
- If the context is relevant, cite the specific documents when providing information
- Be helpful and provide useful answers even if the context is somewhat limited
- If the question cannot be answered at all from the context, politely say so
- Be concise but thorough
- Never make up information - only use what's in the context

Context from documents:
{context}

Previous conversation:
{chat_history}

Current question: {question}

Please provide a helpful answer based on the context above. If the context contains relevant information, use it to answer the question."""

    async def retrieve_relevant_chunks(
        self, 
        query: str, 
        k: int = 5,
        document_ids: Optional[List[UUID]] = None,
        similarity_threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant document chunks using vector similarity search.
        
        Args:
            query: User's question
            k: Number of chunks to retrieve
            document_ids: Optional filter by specific document IDs
            similarity_threshold: Minimum similarity score (0-1)
            
        Returns:
            List of chunk dictionaries with content, metadata, and similarity scores
        """
        try:
            # For now, since we're skipping embeddings in the ingestion pipeline,
            # we'll do a simple text search. In production with embeddings:
            # 1. Generate embedding for the query
            # 2. Use pgvector cosine similarity search
            
            # Build query to get recent chunks from tenant's documents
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
            
            # Filter by specific documents if provided
            if document_ids:
                query_stmt = query_stmt.where(DocumentChunk.document_id.in_(document_ids))
            
            # For basic text matching, use PostgreSQL full-text search with OR logic
            # This is much more flexible than strict keyword matching
            keywords = [kw for kw in query.lower().split() if len(kw) > 2]
            
            if keywords:
                # Use case-insensitive LIKE with OR for any keyword match
                keyword_conditions = [
                    func.lower(DocumentChunk.content).contains(keyword)
                    for keyword in keywords[:5]  # Use up to 5 keywords
                ]
                if keyword_conditions:
                    from sqlalchemy import or_
                    query_stmt = query_stmt.where(or_(*keyword_conditions))
            
            # Order by most recent and limit results
            query_stmt = query_stmt.order_by(DocumentChunk.created_at.desc()).limit(k * 3)  # Get more candidates
            
            result = await self.db.execute(query_stmt)
            rows = result.all()
            
            # If no results with keyword matching, fall back to just getting recent chunks
            if len(rows) == 0 and keywords:
                logger.warning(f"No chunks found with keyword matching, falling back to recent chunks")
                fallback_query = (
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
                    fallback_query = fallback_query.where(DocumentChunk.document_id.in_(document_ids))
                
                fallback_query = fallback_query.order_by(DocumentChunk.created_at.desc()).limit(k)
                result = await self.db.execute(fallback_query)
                rows = result.all()
            
            # Format results
            chunks = []
            for row in rows:
                chunks.append({
                    "chunk_id": str(row.id),
                    "content": row.content,
                    "chunk_index": row.chunk_index,
                    "metadata": row.chunk_metadata or {},
                    "document_id": str(row.document_id),
                    "document_title": row.document_title,
                    "document_type": row.document_type,
                    "similarity": 0.85  # Placeholder - would be actual cosine similarity with embeddings
                })
            
            if len(chunks) > 0:
                logger.info(f"Retrieved {len(chunks)} chunks for query: '{query[:50]}...' from documents: {list(set([c['document_title'] for c in chunks]))}")
            else:
                logger.warning(f"No chunks retrieved for tenant {self.tenant_id}, query: '{query[:50]}...', document_ids: {document_ids}")
            
            return chunks
            
        except Exception as e:
            logger.error(f"Error retrieving chunks: {str(e)}")
            return []

    async def get_conversation_history(
        self, 
        conversation_id: UUID,
        limit: int = 10
    ) -> List[Dict[str, str]]:
        """
        Get recent messages from a conversation.
        
        Args:
            conversation_id: Conversation ID
            limit: Maximum number of messages to retrieve
            
        Returns:
            List of message dictionaries with role and content
        """
        try:
            query = (
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.created_at.desc())
                .limit(limit)
            )
            
            result = await self.db.execute(query)
            messages = result.scalars().all()
            
            # Reverse to get chronological order
            messages = list(reversed(messages))
            
            return [
                {
                    "role": msg.role,
                    "content": msg.content
                }
                for msg in messages
            ]
            
        except Exception as e:
            logger.error(f"Error getting conversation history: {str(e)}")
            return []

    async def generate_answer(
        self,
        question: str,
        context_chunks: List[Dict[str, Any]],
        conversation_history: List[Dict[str, str]]
    ) -> Tuple[str, List[str]]:
        """
        Generate an answer using Gemini with retrieved context.
        
        Args:
            question: User's question
            context_chunks: Retrieved document chunks
            conversation_history: Previous messages
            
        Returns:
            Tuple of (answer_text, source_document_ids)
        """
        try:
            # Format context from chunks
            if context_chunks:
                context_text = "\n\n".join([
                    f"[Document: {chunk['document_title']} - Section {chunk['chunk_index']}]\n{chunk['content']}"
                    for chunk in context_chunks
                ])
                logger.info(f"Using {len(context_chunks)} chunks as context, total chars: {len(context_text)}")
            else:
                context_text = "No documents found. Please upload documents to enable knowledge-based answers."
                logger.warning("No context chunks available for answer generation")
            
            # Format chat history
            history_text = "\n".join([
                f"{msg['role'].title()}: {msg['content']}"
                for msg in conversation_history[-5:]  # Last 5 messages
            ])
            
            # Create prompt
            prompt = self.system_prompt.format(
                context=context_text or "No relevant context found.",
                chat_history=history_text or "No previous conversation.",
                question=question
            )
            
            # Generate response
            response = await self.llm.ainvoke([HumanMessage(content=prompt)])
            answer = response.content
            
            # Extract source document IDs
            source_ids = list(set([chunk["document_id"] for chunk in context_chunks]))
            
            logger.info(f"Generated answer for question: {question[:50]}...")
            return answer, source_ids
            
        except Exception as e:
            logger.error(f"Error generating answer: {str(e)}")
            raise

    async def check_usage_limits(self, user_id: UUID) -> Tuple[bool, Optional[str]]:
        """
        Check if tenant has exceeded monthly message limit.
        
        Args:
            user_id: Current user ID
            
        Returns:
            Tuple of (allowed: bool, error_message: Optional[str])
        """
        try:
            # Get tenant's plan
            query = (
                select(Tenant, Plan)
                .join(Plan, Tenant.plan_id == Plan.id)
                .where(Tenant.id == self.tenant_id)
            )
            result = await self.db.execute(query)
            row = result.first()
            
            if not row:
                return False, "Tenant not found"
            
            tenant, plan = row
            
            # Count messages this month
            first_day_of_month = datetime.utcnow().replace(
                day=1, hour=0, minute=0, second=0, microsecond=0
            )
            
            count_query = (
                select(func.count(UsageEvent.id))
                .where(
                    and_(
                        UsageEvent.tenant_id == self.tenant_id,
                        UsageEvent.type == "message_sent",
                        UsageEvent.created_at >= first_day_of_month
                    )
                )
            )
            result = await self.db.execute(count_query)
            message_count = result.scalar() or 0
            
            # Check limit
            if message_count >= plan.max_messages_per_month:
                return False, f"Monthly message limit ({plan.max_messages_per_month}) exceeded"
            
            return True, None
            
        except Exception as e:
            logger.error(f"Error checking usage limits: {str(e)}")
            return False, "Error checking usage limits"

    async def log_usage(self, message_count: int = 1):
        """
        Log message usage for billing/analytics.
        
        Args:
            message_count: Number of messages to log
        """
        try:
            usage_event = UsageEvent(
                tenant_id=self.tenant_id,
                type="message_sent",
                amount=message_count,
                event_metadata={"model": settings.LLM_MODEL}
            )
            self.db.add(usage_event)
            await self.db.commit()
            
        except Exception as e:
            logger.error(f"Error logging usage: {str(e)}")
            # Don't fail the request if usage logging fails
            pass

    async def chat(
        self,
        question: str,
        conversation_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        document_ids: Optional[List[UUID]] = None
    ) -> Dict[str, Any]:
        """
        Main chat method - retrieves context and generates answer.
        
        Args:
            question: User's question
            conversation_id: Optional existing conversation ID
            user_id: User ID for usage tracking
            document_ids: Optional filter for specific documents
            
        Returns:
            Dictionary with answer, sources, and conversation_id
        """
        try:
            # Check usage limits
            if user_id:
                allowed, error_msg = await self.check_usage_limits(user_id)
                if not allowed:
                    return {
                        "error": error_msg,
                        "answer": None,
                        "sources": []
                    }
            
            # Get conversation history if conversation exists
            conversation_history = []
            if conversation_id:
                conversation_history = await self.get_conversation_history(conversation_id)
            
            # Retrieve relevant chunks
            context_chunks = await self.retrieve_relevant_chunks(
                query=question,
                k=5,
                document_ids=document_ids
            )
            
            # Generate answer
            answer, source_ids = await self.generate_answer(
                question=question,
                context_chunks=context_chunks,
                conversation_history=conversation_history
            )
            
            # Create or get conversation
            if not conversation_id and user_id:
                conversation = Conversation(
                    tenant_id=self.tenant_id,
                    user_id=user_id,
                    title=question[:100]  # First 100 chars of first question
                )
                self.db.add(conversation)
                await self.db.flush()
                conversation_id = conversation.id
            
            # Save messages to database
            if conversation_id:
                # Save user question
                user_message = Message(
                    conversation_id=conversation_id,
                    role="user",
                    content=question
                )
                self.db.add(user_message)
                
                # Save assistant answer
                assistant_message = Message(
                    conversation_id=conversation_id,
                    role="assistant",
                    content=answer,
                    sources_data={
                        "document_ids": source_ids,
                        "chunks": [
                            {
                                "document_id": chunk["document_id"],
                                "document_title": chunk["document_title"],
                                "chunk_index": chunk["chunk_index"]
                            }
                            for chunk in context_chunks
                        ]
                    }
                )
                self.db.add(assistant_message)
                
                await self.db.commit()
            
            # Log usage
            if user_id:
                await self.log_usage(message_count=1)
            
            return {
                "answer": answer,
                "sources": [
                    {
                        "document_id": chunk["document_id"],
                        "document_title": chunk["document_title"],
                        "chunk_content": chunk["content"][:200] + "...",  # Preview
                        "similarity": chunk["similarity"]
                    }
                    for chunk in context_chunks
                ],
                "conversation_id": str(conversation_id) if conversation_id else None
            }
            
        except Exception as e:
            logger.error(f"Error in chat: {str(e)}")
            raise
