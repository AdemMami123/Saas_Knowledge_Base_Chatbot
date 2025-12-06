"""
Pydantic schemas for chat and conversation endpoints.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
from uuid import UUID


# ============================================================================
# Chat Schemas
# ============================================================================

class ChatRequest(BaseModel):
    """Request schema for chat endpoint"""
    question: str = Field(..., min_length=1, max_length=2000, description="User's question")
    conversation_id: Optional[UUID] = Field(None, description="Existing conversation ID to continue")
    document_ids: Optional[List[UUID]] = Field(None, description="Filter to specific documents")
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "What are the main features of the product?",
                "conversation_id": None,
                "document_ids": None
            }
        }


class SourceReference(BaseModel):
    """Source document reference in chat response"""
    document_id: str
    document_title: str
    chunk_content: str
    similarity: float


class ChatResponse(BaseModel):
    """Response schema for chat endpoint"""
    answer: str = Field(..., description="AI-generated answer")
    sources: List[SourceReference] = Field(default=[], description="Source document references")
    conversation_id: Optional[str] = Field(None, description="Conversation ID for follow-up")
    error: Optional[str] = Field(None, description="Error message if any")
    
    class Config:
        json_schema_extra = {
            "example": {
                "answer": "The product has three main features: feature A, feature B, and feature C.",
                "sources": [
                    {
                        "document_id": "123e4567-e89b-12d3-a456-426614174000",
                        "document_title": "Product Overview.pdf",
                        "chunk_content": "The product offers feature A which...",
                        "similarity": 0.92
                    }
                ],
                "conversation_id": "123e4567-e89b-12d3-a456-426614174001",
                "error": None
            }
        }


# ============================================================================
# Conversation Schemas
# ============================================================================

class MessageBase(BaseModel):
    """Base schema for messages"""
    role: str = Field(..., description="Message role: user, assistant, or system")
    content: str = Field(..., description="Message content")


class MessageCreate(MessageBase):
    """Schema for creating a message"""
    conversation_id: UUID
    sources_data: Optional[Dict[str, Any]] = None


class MessageResponse(MessageBase):
    """Schema for message response"""
    id: UUID
    conversation_id: UUID
    sources_data: Optional[Dict[str, Any]] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class ConversationCreate(BaseModel):
    """Schema for creating a conversation"""
    title: Optional[str] = Field(None, max_length=200)


class ConversationResponse(BaseModel):
    """Schema for conversation response"""
    id: UUID
    tenant_id: UUID
    user_id: UUID
    title: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    message_count: Optional[int] = 0
    
    class Config:
        from_attributes = True


class ConversationWithMessages(ConversationResponse):
    """Schema for conversation with messages"""
    messages: List[MessageResponse] = []


class ConversationListResponse(BaseModel):
    """Schema for list of conversations"""
    conversations: List[ConversationResponse]
    total: int
    skip: int
    limit: int


# ============================================================================
# Usage Schemas
# ============================================================================

class UsageStats(BaseModel):
    """Schema for usage statistics"""
    messages_used: int
    messages_limit: int
    documents_used: int
    documents_limit: int
    storage_used_mb: float
    storage_limit_mb: int
    plan_name: str
