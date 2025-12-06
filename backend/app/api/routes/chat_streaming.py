"""
Streaming chat endpoint for real-time AI responses.
"""
import logging
from typing import AsyncIterator
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
import json

from app.db.session import get_db
from app.api.dependencies import get_current_user_with_tenant
from app.db.models import User, Tenant, Conversation, Message
from app.schemas.chat import ChatRequest
from app.services.rag_service import RAGService
from app.services.rag_advanced import StreamingRAGService, HybridSearchService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat/stream", tags=["chat-streaming"])


async def generate_stream_response(
    rag_service: RAGService,
    streaming_service: StreamingRAGService,
    hybrid_search: HybridSearchService,
    request: ChatRequest,
    user: User,
    conversation_id: UUID = None
) -> AsyncIterator[str]:
    """
    Generate streaming response with Server-Sent Events format.
    """
    try:
        # Get conversation history
        conversation_history = []
        if conversation_id:
            conversation_history = await rag_service.get_conversation_history(conversation_id)
        
        # Retrieve relevant chunks using hybrid search
        context_chunks = await hybrid_search.hybrid_search(
            query=request.question,
            k=5,
            document_ids=request.document_ids
        )
        
        # Stream the answer
        full_answer = ""
        async for token in streaming_service.stream_answer(
            question=request.question,
            context_chunks=context_chunks,
            conversation_history=conversation_history
        ):
            full_answer += token
            # Send token as SSE
            yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"
        
        # Send sources
        sources = [
            {
                "document_id": chunk["document_id"],
                "document_title": chunk["document_title"],
                "chunk_content": chunk["content"][:200] + "...",
                "similarity": chunk["similarity"]
            }
            for chunk in context_chunks
        ]
        yield f"data: {json.dumps({'type': 'sources', 'content': sources})}\n\n"
        
        # Save to database
        if not conversation_id:
            # Create new conversation
            from app.db.models import Conversation
            conversation = Conversation(
                tenant_id=rag_service.tenant_id,
                user_id=user.id,
                title=request.question[:100]
            )
            rag_service.db.add(conversation)
            await rag_service.db.flush()
            conversation_id = conversation.id
        
        # Save messages
        user_message = Message(
            conversation_id=conversation_id,
            role="user",
            content=request.question
        )
        rag_service.db.add(user_message)
        
        assistant_message = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=full_answer,
            sources_data={
                "document_ids": [c["document_id"] for c in context_chunks],
                "chunks": [
                    {
                        "document_id": c["document_id"],
                        "document_title": c["document_title"],
                        "chunk_index": c.get("chunk_index", 0)
                    }
                    for c in context_chunks
                ]
            }
        )
        rag_service.db.add(assistant_message)
        await rag_service.db.commit()
        
        # Send conversation ID
        yield f"data: {json.dumps({'type': 'conversation_id', 'content': str(conversation_id)})}\n\n"
        
        # Send done signal
        yield f"data: {json.dumps({'type': 'done'})}\n\n"
        
    except Exception as e:
        logger.error(f"Streaming error: {str(e)}")
        yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"


@router.post("")
async def stream_chat(
    request: ChatRequest,
    user_tenant: tuple[User, Tenant] = Depends(get_current_user_with_tenant),
    db: AsyncSession = Depends(get_db)
):
    """
    Stream chat responses in real-time using Server-Sent Events.
    
    Returns a stream of JSON events:
    - `{"type": "token", "content": "word"}` - Individual response tokens
    - `{"type": "sources", "content": [...]}` - Source documents
    - `{"type": "conversation_id", "content": "uuid"}` - Conversation ID
    - `{"type": "done"}` - Stream complete
    - `{"type": "error", "content": "message"}` - Error occurred
    """
    try:
        user, tenant = user_tenant
        
        # Initialize services
        rag_service = RAGService(db=db, tenant_id=tenant.id)
        
        # Check usage limits
        allowed, error_msg = await rag_service.check_usage_limits(user.id)
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=error_msg
            )
        
        # Create streaming service
        streaming_service = StreamingRAGService(
            llm=rag_service.llm,
            system_prompt=rag_service.system_prompt
        )
        
        # Create hybrid search service
        hybrid_search = HybridSearchService(db=db, tenant_id=tenant.id)
        
        # Return streaming response
        return StreamingResponse(
            generate_stream_response(
                rag_service=rag_service,
                streaming_service=streaming_service,
                hybrid_search=hybrid_search,
                request=request,
                user=user,
                conversation_id=request.conversation_id
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in streaming chat: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process chat request: {str(e)}"
        )
