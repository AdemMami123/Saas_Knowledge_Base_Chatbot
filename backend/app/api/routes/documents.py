"""Document upload and management routes"""
import os
import uuid
from pathlib import Path
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, BackgroundTasks
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models import User, Tenant, Document, DocumentStatus
from app.schemas.document import DocumentResponse, DocumentListResponse
from app.api.dependencies import get_current_user, get_current_tenant
from app.core.config import settings
from app.services.ingestion_worker import process_document_task

router = APIRouter()

# Ensure upload directory exists
UPLOAD_DIR = Path(settings.UPLOAD_DIR)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload a document for the current tenant.
    Supported file types: PDF, DOCX, TXT
    """
    # Validate file type
    allowed_extensions = {'.pdf', '.docx', '.txt', '.doc'}
    file_ext = Path(file.filename or "").suffix.lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type {file_ext} not supported. Allowed types: {', '.join(allowed_extensions)}"
        )
    
    # Check file size
    contents = await file.read()
    file_size = len(contents)
    
    if file_size > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size {file_size} bytes exceeds maximum {settings.MAX_FILE_SIZE} bytes"
        )
    
    # Generate unique filename
    file_id = str(uuid.uuid4())
    safe_filename = f"{file_id}{file_ext}"
    
    # Create tenant-specific directory
    tenant_dir = UPLOAD_DIR / str(current_tenant.id)
    tenant_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = tenant_dir / safe_filename
    
    # Save file
    with open(file_path, 'wb') as f:
        f.write(contents)
    
    # Determine file type
    file_type_map = {
        '.pdf': 'pdf',
        '.docx': 'docx',
        '.doc': 'docx',
        '.txt': 'txt'
    }
    file_type = file_type_map.get(file_ext, 'unknown')
    
    # Create document record
    document = Document(
        id=uuid.UUID(file_id),
        tenant_id=current_tenant.id,
        title=file.filename or safe_filename,
        type=file_type,
        storage_path=str(file_path),
        file_size=file_size,
        status=DocumentStatus.PENDING.value,  # Store as string
        uploaded_by=current_user.id
    )
    
    db.add(document)
    await db.commit()
    await db.refresh(document)
    
    # Trigger background ingestion task
    background_tasks.add_task(process_document_task, str(document.id), db)
    
    return DocumentResponse(
        id=str(document.id),
        tenant_id=str(document.tenant_id),
        title=document.title,
        type=document.type,
        storage_path=document.storage_path,
        file_size=document.file_size,
        status=document.status,  # Status is already a string
        error_message=document.error_message,
        chunk_count=document.chunk_count or 0,
        uploaded_by=str(document.uploaded_by) if document.uploaded_by else None,
        created_at=document.created_at,
        updated_at=document.updated_at
    )


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    current_user: User = Depends(get_current_user),
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 100
):
    """
    List all documents for the current tenant.
    """
    # Count total documents
    count_stmt = select(func.count()).select_from(Document).where(
        Document.tenant_id == current_tenant.id
    )
    total_result = await db.execute(count_stmt)
    total = total_result.scalar() or 0
    
    # Get documents
    stmt = select(Document).where(
        Document.tenant_id == current_tenant.id
    ).order_by(Document.created_at.desc()).offset(skip).limit(limit)
    
    result = await db.execute(stmt)
    documents = result.scalars().all()
    
    return DocumentListResponse(
        documents=[
            DocumentResponse(
                id=str(doc.id),
                tenant_id=str(doc.tenant_id),
                title=doc.title,
                type=doc.type,
                storage_path=doc.storage_path,
                file_size=doc.file_size,
                status=doc.status,  # Status is already a string
                error_message=doc.error_message,
                chunk_count=doc.chunk_count or 0,
                uploaded_by=str(doc.uploaded_by) if doc.uploaded_by else None,
                created_at=doc.created_at,
                updated_at=doc.updated_at
            )
            for doc in documents
        ],
        total=total
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific document by ID.
    """
    stmt = select(Document).where(
        Document.id == uuid.UUID(document_id),
        Document.tenant_id == current_tenant.id
    )
    result = await db.execute(stmt)
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    return DocumentResponse(
        id=str(document.id),
        tenant_id=str(document.tenant_id),
        title=document.title,
        type=document.type,
        storage_path=document.storage_path,
        file_size=document.file_size,
        status=document.status,  # Status is already a string
        error_message=document.error_message,
        chunk_count=document.chunk_count or 0,
        uploaded_by=str(document.uploaded_by) if document.uploaded_by else None,
        created_at=document.created_at,
        updated_at=document.updated_at
    )


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a document and its associated file.
    """
    stmt = select(Document).where(
        Document.id == uuid.UUID(document_id),
        Document.tenant_id == current_tenant.id
    )
    result = await db.execute(stmt)
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Delete file from storage
    if document.storage_path and os.path.exists(document.storage_path):
        try:
            os.remove(document.storage_path)
        except Exception as e:
            # Log error but continue with database deletion
            print(f"Error deleting file {document.storage_path}: {e}")
    
    # Delete document record
    await db.delete(document)
    await db.commit()
    
    return {"message": "Document deleted successfully"}


@router.post("/{document_id}/ingest")
async def trigger_ingestion(
    document_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db)
):
    """
    Manually trigger ingestion for a document.
    Useful for reprocessing failed documents.
    """
    stmt = select(Document).where(
        Document.id == uuid.UUID(document_id),
        Document.tenant_id == current_tenant.id
    )
    result = await db.execute(stmt)
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Trigger background ingestion task
    background_tasks.add_task(process_document_task, document_id, db)
    
    return {
        "message": "Ingestion triggered",
        "document_id": document_id,
        "status": "processing"
    }
