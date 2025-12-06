"""Pydantic schemas for Document models"""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class DocumentCreate(BaseModel):
    """Schema for document creation"""
    title: str = Field(..., min_length=1, max_length=255)
    type: str = Field(..., description="File type: pdf, docx, txt, url")
    

class DocumentResponse(BaseModel):
    """Schema for document response"""
    id: str
    tenant_id: str
    title: str
    type: str
    storage_path: Optional[str] = None
    file_size: Optional[int] = None
    status: str  # pending, processing, ready, failed
    error_message: Optional[str] = None
    chunk_count: int = 0
    uploaded_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class DocumentListResponse(BaseModel):
    """Schema for listing documents"""
    documents: list[DocumentResponse]
    total: int


class DocumentUpdate(BaseModel):
    """Schema for document update"""
    status: Optional[str] = None
    error_message: Optional[str] = None
    chunk_count: Optional[int] = None
