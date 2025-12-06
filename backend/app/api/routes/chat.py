"""
Chat API routes.
Handles chat conversations with RAG-powered responses.
"""
import logging
from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.api.dependencies import get_current_user_with_tenant
from app.db.models import User, Tenant, Conversation, Message, UsageEvent, Plan
from app.schemas.chat import (
    ChatRequest, ChatResponse, 
    ConversationResponse, ConversationWithMessages,
    ConversationListResponse, UsageStats
)
from app.services.rag_service import RAGService
from app.services.conversation_utils import ConversationUtilities
from datetime import datetime

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    user_tenant: tuple[User, Tenant] = Depends(get_current_user_with_tenant),
    db: AsyncSession = Depends(get_db)
):
    """
    Chat with AI using RAG to answer questions based on uploaded documents.
    
    - **question**: The user's question (required)
    - **conversation_id**: Optional ID to continue an existing conversation
    - **document_ids**: Optional list of document IDs to limit search scope
    
    Returns an AI-generated answer grounded in the tenant's documents with source references.
    """
    try:
        user, tenant = user_tenant
        
        # Initialize RAG service
        rag_service = RAGService(db=db, tenant_id=tenant.id)
        
        # Process chat request
        result = await rag_service.chat(
            question=request.question,
            conversation_id=request.conversation_id,
            user_id=user.id,
            document_ids=request.document_ids
        )
        
        # Check for errors
        if result.get("error"):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=result["error"]
            )
        
        return ChatResponse(
            answer=result["answer"],
            sources=result["sources"],
            conversation_id=result["conversation_id"],
            error=None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in chat endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process chat request: {str(e)}"
        )


@router.get("/conversations", response_model=ConversationListResponse)
async def list_conversations(
    skip: int = 0,
    limit: int = 20,
    user_tenant: tuple[User, Tenant] = Depends(get_current_user_with_tenant),
    db: AsyncSession = Depends(get_db)
):
    """
    List all conversations for the current user and tenant.
    
    Returns paginated list of conversations with message counts.
    """
    try:
        user, tenant = user_tenant
        
        # Count total conversations
        count_query = (
            select(func.count(Conversation.id))
            .where(
                and_(
                    Conversation.tenant_id == tenant.id,
                    Conversation.user_id == user.id
                )
            )
        )
        result = await db.execute(count_query)
        total = result.scalar() or 0
        
        # Get conversations with message counts
        query = (
            select(
                Conversation,
                func.count(Message.id).label("message_count")
            )
            .outerjoin(Message, Conversation.id == Message.conversation_id)
            .where(
                and_(
                    Conversation.tenant_id == tenant.id,
                    Conversation.user_id == user.id
                )
            )
            .group_by(Conversation.id)
            .order_by(Conversation.updated_at.desc())
            .offset(skip)
            .limit(limit)
        )
        
        result = await db.execute(query)
        rows = result.all()
        
        conversations = []
        for row in rows:
            conv = row[0]
            msg_count = row[1]
            conversations.append(
                ConversationResponse(
                    id=conv.id,
                    tenant_id=conv.tenant_id,
                    user_id=conv.user_id,
                    title=conv.title,
                    created_at=conv.created_at,
                    updated_at=conv.updated_at,
                    message_count=msg_count
                )
            )
        
        return ConversationListResponse(
            conversations=conversations,
            total=total,
            skip=skip,
            limit=limit
        )
        
    except Exception as e:
        logger.error(f"Error listing conversations: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list conversations"
        )


@router.get("/conversations/{conversation_id}", response_model=ConversationWithMessages)
async def get_conversation(
    conversation_id: UUID,
    user_tenant: tuple[User, Tenant] = Depends(get_current_user_with_tenant),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific conversation with all its messages.
    
    Returns conversation details and all messages in chronological order.
    """
    try:
        user, tenant = user_tenant
        
        # Get conversation
        query = (
            select(Conversation)
            .where(
                and_(
                    Conversation.id == conversation_id,
                    Conversation.tenant_id == tenant.id,
                    Conversation.user_id == user.id
                )
            )
        )
        result = await db.execute(query)
        conversation = result.scalar_one_or_none()
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Get messages
        messages_query = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
        )
        result = await db.execute(messages_query)
        messages = result.scalars().all()
        
        return ConversationWithMessages(
            id=conversation.id,
            tenant_id=conversation.tenant_id,
            user_id=conversation.user_id,
            title=conversation.title,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
            message_count=len(messages),
            messages=[
                {
                    "id": msg.id,
                    "conversation_id": msg.conversation_id,
                    "role": msg.role,
                    "content": msg.content,
                    "sources_data": msg.sources_data,
                    "created_at": msg.created_at
                }
                for msg in messages
            ]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting conversation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get conversation"
        )


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: UUID,
    user_tenant: tuple[User, Tenant] = Depends(get_current_user_with_tenant),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a conversation and all its messages.
    
    This action cannot be undone.
    """
    try:
        user, tenant = user_tenant
        
        # Get conversation
        query = (
            select(Conversation)
            .where(
                and_(
                    Conversation.id == conversation_id,
                    Conversation.tenant_id == tenant.id,
                    Conversation.user_id == user.id
                )
            )
        )
        result = await db.execute(query)
        conversation = result.scalar_one_or_none()
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Delete conversation (messages will cascade delete)
        await db.delete(conversation)
        await db.commit()
        
        return {"message": "Conversation deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting conversation: {str(e)}")
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete conversation"
        )


@router.get("/usage", response_model=UsageStats)
async def get_usage_stats(
    user_tenant: tuple[User, Tenant] = Depends(get_current_user_with_tenant),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current usage statistics for the tenant.
    
    Returns message count, document count, storage usage, and plan limits.
    """
    try:
        user, tenant = user_tenant
        
        # Get plan details
        plan_query = select(Plan).where(Plan.id == tenant.plan_id)
        result = await db.execute(plan_query)
        plan = result.scalar_one()
        
        # Count messages this month
        first_day_of_month = datetime.utcnow().replace(
            day=1, hour=0, minute=0, second=0, microsecond=0
        )
        
        messages_query = (
            select(func.count(UsageEvent.id))
            .where(
                and_(
                    UsageEvent.tenant_id == tenant.id,
                    UsageEvent.type == "message_sent",
                    UsageEvent.created_at >= first_day_of_month
                )
            )
        )
        result = await db.execute(messages_query)
        messages_used = result.scalar() or 0
        
        # Count documents
        from app.db.models import Document
        docs_query = (
            select(func.count(Document.id))
            .where(Document.tenant_id == tenant.id)
        )
        result = await db.execute(docs_query)
        documents_used = result.scalar() or 0
        
        # Calculate storage
        storage_query = (
            select(func.coalesce(func.sum(Document.file_size), 0))
            .where(Document.tenant_id == tenant.id)
        )
        result = await db.execute(storage_query)
        storage_bytes = result.scalar() or 0
        storage_mb = storage_bytes / (1024 * 1024)
        
        return UsageStats(
            messages_used=messages_used,
            messages_limit=plan.max_messages_per_month,
            documents_used=documents_used,
            documents_limit=plan.max_documents,
            storage_used_mb=round(storage_mb, 2),
            storage_limit_mb=plan.max_storage_mb,
            plan_name=plan.name
        )
        
    except Exception as e:
        logger.error(f"Error getting usage stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get usage statistics"
        )


@router.get("/conversations/search", response_model=List[ConversationResponse])
async def search_conversations(
    query: str,
    limit: int = 20,
    user_tenant: tuple[User, Tenant] = Depends(get_current_user_with_tenant),
    db: AsyncSession = Depends(get_db)
):
    """
    Search conversations by title or message content.
    
    Args:
        query: Search query string
        limit: Maximum number of results (default: 20)
    
    Returns:
        List of matching conversations ordered by relevance
    """
    try:
        user, tenant = user_tenant
        
        # Initialize conversation utilities
        conv_utils = ConversationUtilities(db=db, tenant_id=tenant.id)
        
        # Search conversations
        conversations = await conv_utils.search_conversations(
            user_id=user.id,
            search_query=query,
            limit=limit
        )
        
        return [
            ConversationResponse(
                id=conv.id,
                title=conv.title,
                created_at=conv.created_at,
                updated_at=conv.updated_at,
                message_count=0  # Can add count if needed
            )
            for conv in conversations
        ]
        
    except Exception as e:
        logger.error(f"Error searching conversations: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search conversations"
        )


@router.post("/conversations/{conversation_id}/generate-title")
async def generate_title(
    conversation_id: UUID,
    user_tenant: tuple[User, Tenant] = Depends(get_current_user_with_tenant),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate and update a conversation title based on its messages.
    
    Returns:
        Updated conversation with new title
    """
    try:
        user, tenant = user_tenant
        
        # Verify conversation belongs to user
        query = (
            select(Conversation)
            .where(
                and_(
                    Conversation.id == conversation_id,
                    Conversation.tenant_id == tenant.id,
                    Conversation.user_id == user.id
                )
            )
        )
        result = await db.execute(query)
        conversation = result.scalar_one_or_none()
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Generate title
        conv_utils = ConversationUtilities(db=db, tenant_id=tenant.id)
        await conv_utils.update_conversation_title(conversation_id)
        
        # Return updated conversation
        await db.refresh(conversation)
        
        return ConversationResponse(
            id=conversation.id,
            title=conversation.title,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
            message_count=0
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating title: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate conversation title"
        )


@router.get("/conversations/{conversation_id}/export")
async def export_conversation(
    conversation_id: UUID,
    format: str = "markdown",
    user_tenant: tuple[User, Tenant] = Depends(get_current_user_with_tenant),
    db: AsyncSession = Depends(get_db)
):
    """
    Export conversation in specified format.
    
    Args:
        format: Export format ('markdown', 'json', 'text')
    
    Returns:
        Conversation in requested format
    """
    try:
        user, tenant = user_tenant
        
        # Verify conversation belongs to user
        query = (
            select(Conversation)
            .where(
                and_(
                    Conversation.id == conversation_id,
                    Conversation.tenant_id == tenant.id,
                    Conversation.user_id == user.id
                )
            )
        )
        result = await db.execute(query)
        conversation = result.scalar_one_or_none()
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Export conversation
        conv_utils = ConversationUtilities(db=db, tenant_id=tenant.id)
        exported = await conv_utils.export_conversation(
            conversation_id=conversation_id,
            format=format
        )
        
        if not exported:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to export conversation"
            )
        
        # Set appropriate content type
        content_types = {
            "markdown": "text/markdown",
            "json": "application/json",
            "text": "text/plain"
        }
        
        from fastapi.responses import Response
        return Response(
            content=exported,
            media_type=content_types.get(format, "text/plain"),
            headers={
                "Content-Disposition": f'attachment; filename="conversation_{conversation_id}.{format}"'
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting conversation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export conversation"
        )


@router.post("/retrieval-debug")
async def get_retrieval_debug(
    question: str,
    document_ids: Optional[List[UUID]] = None,
    user_tenant: tuple[User, Tenant] = Depends(get_current_user_with_tenant),
    db: AsyncSession = Depends(get_db)
):
    """
    Debug endpoint to see how multi-query retrieval processes a question.
    
    Shows:
    - Generated query variations
    - Retrieval results for each variation
    - Deduplication and ranking process
    - Final ranked results
    
    Useful for understanding retrieval behavior and debugging retrieval issues.
    
    Parameters:
    - **question**: Question to analyze
    - **document_ids**: Optional list of document IDs to filter by
    """
    try:
        user, tenant = user_tenant
        
        from app.services.rag_service_enhanced import EnhancedRAGService
        
        rag_service = EnhancedRAGService(db=db, tenant_id=tenant.id)
        
        stats = await rag_service.get_retrieval_debug_info(
            question=question,
            document_ids=document_ids
        )
        
        return {
            "status": "success",
            "debug_info": stats
        }
        
    except Exception as e:
        logger.error(f"Error in retrieval debug endpoint: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
            "question": question
        }


@router.get("/multi-query/config")
async def get_multi_query_config(
    user_tenant: tuple[User, Tenant] = Depends(get_current_user_with_tenant),
):
    """
    Get current multi-query retrieval configuration.
    
    Returns:
    - Enabled/disabled status
    - Number of variations generated
    - Temperature for variation generation
    - Hybrid search weights
    """
    from app.core.config import settings
    
    return {
        "multi_query": {
            "enabled": settings.MULTI_QUERY_ENABLED,
            "num_variations": settings.MULTI_QUERY_NUM_VARIATIONS,
            "temperature": settings.MULTI_QUERY_TEMPERATURE,
        },
        "hybrid_search": {
            "vector_weight": settings.HYBRID_SEARCH_VECTOR_WEIGHT,
            "keyword_weight": settings.HYBRID_SEARCH_KEYWORD_WEIGHT,
        },
        "query_reformulation": {
            "enabled": settings.QUERY_REFORMULATION_ENABLED,
            "context_turns": settings.QUERY_REFORMULATION_CONTEXT_TURNS,
        }
    }

