"""
Quick script to check if there are documents and chunks in the database.
"""
import asyncio
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.db.models import Document, DocumentChunk, Tenant
from app.core.config import settings


async def check_database():
    """Check database for documents and chunks"""
    
    # Create engine
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        # Count tenants
        result = await session.execute(select(func.count(Tenant.id)))
        tenant_count = result.scalar()
        print(f"📊 Total Tenants: {tenant_count}")
        
        # Get all tenants
        result = await session.execute(select(Tenant))
        tenants = result.scalars().all()
        
        for tenant in tenants:
            print(f"\n{'='*60}")
            print(f"🏢 Tenant: {tenant.name} (ID: {tenant.id})")
            print(f"{'='*60}")
            
            # Count documents for this tenant
            result = await session.execute(
                select(func.count(Document.id))
                .where(Document.tenant_id == tenant.id)
            )
            doc_count = result.scalar()
            print(f"  📄 Total Documents: {doc_count}")
            
            # Get documents
            result = await session.execute(
                select(Document)
                .where(Document.tenant_id == tenant.id)
            )
            documents = result.scalars().all()
            
            for doc in documents:
                print(f"\n  📖 Document: {doc.title}")
                print(f"     - ID: {doc.id}")
                print(f"     - Status: {doc.status}")
                print(f"     - Type: {doc.type}")
                print(f"     - Chunk Count: {doc.chunk_count}")
                
                # Count actual chunks
                result = await session.execute(
                    select(func.count(DocumentChunk.id))
                    .where(DocumentChunk.document_id == doc.id)
                )
                actual_chunks = result.scalar()
                print(f"     - Actual Chunks in DB: {actual_chunks}")
                
                if actual_chunks > 0:
                    # Show first chunk as sample
                    result = await session.execute(
                        select(DocumentChunk)
                        .where(DocumentChunk.document_id == doc.id)
                        .limit(1)
                    )
                    chunk = result.scalar()
                    if chunk:
                        print(f"     - Sample chunk content (first 100 chars): {chunk.content[:100]}...")
            
            # Count total chunks for tenant
            result = await session.execute(
                select(func.count(DocumentChunk.id))
                .where(DocumentChunk.tenant_id == tenant.id)
            )
            total_chunks = result.scalar()
            print(f"\n  💾 Total Chunks for Tenant: {total_chunks}")
        
        if tenant_count == 0:
            print("\n⚠️  No tenants found in database!")
            print("   Please register a user and create a tenant first.")
    
    await engine.dispose()


if __name__ == "__main__":
    print("🔍 Checking database for documents and chunks...\n")
    asyncio.run(check_database())
    print("\n✅ Database check complete!")
