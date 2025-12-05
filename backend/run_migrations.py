"""Run migrations directly using asyncpg"""
import asyncio
import asyncpg
from app.core.config import settings


async def run_migrations():
    # Extract connection parameters from DATABASE_URL
    url = settings.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")
    
    conn = await asyncpg.connect(url)
    
    try:
        print("🔄 Creating tables...")
        
        # Plans table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS plans (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                name VARCHAR UNIQUE NOT NULL,
                max_documents INTEGER NOT NULL,
                max_storage_mb INTEGER NOT NULL,
                max_messages_per_month INTEGER NOT NULL,
                max_members INTEGER NOT NULL,
                price_monthly FLOAT NOT NULL,
                price_yearly FLOAT NOT NULL,
                features JSONB,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        print("✅ plans table created")
        
        # Users table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                email VARCHAR UNIQUE NOT NULL,
                hashed_password VARCHAR,
                full_name VARCHAR,
                auth_provider VARCHAR,
                auth_provider_id VARCHAR,
                is_active BOOLEAN DEFAULT true,
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            )
        """)
        await conn.execute("CREATE INDEX IF NOT EXISTS ix_users_email ON users(email)")
        print("✅ users table created")
        
        # Tenants table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS tenants (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                name VARCHAR NOT NULL,
                slug VARCHAR UNIQUE NOT NULL,
                plan_id UUID NOT NULL REFERENCES plans(id),
                active_until TIMESTAMP,
                is_active BOOLEAN DEFAULT true,
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            )
        """)
        await conn.execute("CREATE INDEX IF NOT EXISTS ix_tenants_slug ON tenants(slug)")
        print("✅ tenants table created")
        
        # Memberships table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS memberships (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
                role VARCHAR NOT NULL,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        await conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS ix_memberships_user_tenant ON memberships(user_id, tenant_id)")
        print("✅ memberships table created")
        
        # Documents table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
                title VARCHAR NOT NULL,
                type VARCHAR NOT NULL,
                storage_path VARCHAR,
                file_size INTEGER,
                status VARCHAR DEFAULT 'pending',
                error_message TEXT,
                chunk_count INTEGER DEFAULT 0,
                uploaded_by UUID REFERENCES users(id) ON DELETE SET NULL,
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            )
        """)
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_documents_tenant ON documents(tenant_id)")
        await conn.execute("CREATE INDEX IF NOT EXISTS idx_documents_status ON documents(status)")
        print("✅ documents table created")
        
        # Document chunks table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS document_chunks (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
                document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                chunk_index INTEGER NOT NULL,
                content TEXT NOT NULL,
                chunk_metadata JSONB,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        await conn.execute("CREATE INDEX IF NOT EXISTS ix_chunks_document ON document_chunks(document_id, chunk_index)")
        await conn.execute("CREATE INDEX IF NOT EXISTS ix_chunks_tenant ON document_chunks(tenant_id)")
        print("✅ document_chunks table created")
        
        # Embeddings table with vector
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS embeddings (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                chunk_id UUID UNIQUE NOT NULL REFERENCES document_chunks(id) ON DELETE CASCADE,
                embedding vector(1536) NOT NULL,
                model_name VARCHAR DEFAULT 'text-embedding-3-small',
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS ix_embeddings_vector 
            ON embeddings USING ivfflat (embedding vector_cosine_ops) 
            WITH (lists = 100)
        """)
        print("✅ embeddings table with vector index created")
        
        # Conversations table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
                user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                title VARCHAR,
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            )
        """)
        await conn.execute("CREATE INDEX IF NOT EXISTS ix_conversations_tenant_user ON conversations(tenant_id, user_id)")
        print("✅ conversations table created")
        
        # Messages table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                role VARCHAR NOT NULL,
                content TEXT NOT NULL,
                sources_data JSONB,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        await conn.execute("CREATE INDEX IF NOT EXISTS ix_messages_conversation ON messages(conversation_id, created_at)")
        print("✅ messages table created")
        
        # Usage events table
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS usage_events (
                id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
                tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
                type VARCHAR NOT NULL,
                amount INTEGER NOT NULL,
                event_metadata JSONB,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        await conn.execute("CREATE INDEX IF NOT EXISTS ix_usage_tenant_type_date ON usage_events(tenant_id, type, created_at)")
        print("✅ usage_events table created")
        
        # Seed default plans
        existing = await conn.fetchval("SELECT COUNT(*) FROM plans")
        if existing == 0:
            await conn.execute("""
                INSERT INTO plans (name, max_documents, max_storage_mb, max_messages_per_month, max_members, price_monthly, price_yearly, features)
                VALUES 
                    ('free', 10, 100, 100, 2, 0, 0, '{"support": "community"}'),
                    ('starter', 100, 1000, 1000, 5, 29, 290, '{"support": "email", "custom_branding": false}'),
                    ('pro', -1, 10000, 10000, 20, 99, 990, '{"support": "priority", "custom_branding": true, "api_access": true}')
            """)
            print("✅ Default plans seeded")
        else:
            print(f"ℹ️  Plans already exist ({existing} records)")
        
        print("\n✨ All migrations completed successfully!")
        
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(run_migrations())
