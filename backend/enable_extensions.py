"""Enable pgvector extension in Neon database"""
import asyncio
import asyncpg
from app.core.config import settings


async def enable_pgvector():
    # Extract connection parameters from DATABASE_URL
    url = settings.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")
    
    conn = await asyncpg.connect(url)
    
    try:
        # Enable uuid-ossp extension
        await conn.execute("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\"")
        print("✅ uuid-ossp extension enabled")
        
        # Enable pgvector extension
        await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        print("✅ pgvector extension enabled")
        
        # Verify
        result = await conn.fetch("SELECT * FROM pg_extension WHERE extname IN ('uuid-ossp', 'vector')")
        print("\n📋 Installed extensions:")
        for row in result:
            print(f"  - {row['extname']}")
            
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(enable_pgvector())
