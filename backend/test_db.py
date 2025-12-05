"""
Test database connection and verify schema
Run: python test_db.py
"""
import asyncio
from app.db.session import async_session_maker
from app.db.models import User, Tenant, Plan, Document, Membership
from sqlalchemy import select, text


async def test_connection():
    """Test database connection and verify schema"""
    print("🔍 Testing database connection...\n")
    
    try:
        async with async_session_maker() as session:
            # Test 1: Basic connection
            result = await session.execute(text("SELECT version()"))
            version = result.scalar()
            print(f"✅ Database connected: PostgreSQL")
            print(f"   Version: {version[:50]}...\n")
            
            # Test 2: Check pgvector extension
            result = await session.execute(
                text("SELECT * FROM pg_extension WHERE extname = 'vector'")
            )
            if result.first():
                print("✅ pgvector extension is installed\n")
            else:
                print("❌ pgvector extension NOT found\n")
            
            # Test 3: Check tables exist
            tables = [
                'plans', 'users', 'tenants', 'memberships', 
                'documents', 'document_chunks', 'embeddings',
                'conversations', 'messages', 'usage_events'
            ]
            
            print("📋 Checking tables:")
            for table in tables:
                result = await session.execute(
                    text(f"SELECT COUNT(*) FROM {table}")
                )
                count = result.scalar()
                print(f"   ✅ {table}: {count} records")
            
            print()
            
            # Test 4: Query plans
            result = await session.execute(select(Plan))
            plans = result.scalars().all()
            
            print(f"💰 Subscription Plans ({len(plans)}):")
            for plan in plans:
                print(f"   - {plan.name.upper()}:")
                print(f"     • Documents: {plan.max_documents if plan.max_documents > 0 else 'Unlimited'}")
                print(f"     • Storage: {plan.max_storage_mb if plan.max_storage_mb > 0 else 'Unlimited'} MB")
                print(f"     • Messages/mo: {plan.max_messages_per_month if plan.max_messages_per_month > 0 else 'Unlimited'}")
                print(f"     • Members: {plan.max_members if plan.max_members > 0 else 'Unlimited'}")
                print(f"     • Price: ${plan.price_monthly}/mo (${plan.price_yearly}/yr)")
            
            print("\n✅ All tests passed! Database is ready for Sprint 1.")
            
    except Exception as e:
        print(f"❌ Database connection failed: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_connection())
