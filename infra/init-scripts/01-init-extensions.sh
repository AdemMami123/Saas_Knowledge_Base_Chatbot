#!/bin/bash
# Initialize pgvector extension

set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    -- Enable pgvector extension
    CREATE EXTENSION IF NOT EXISTS vector;
    
    -- Enable UUID extension
    CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
    
    -- Verify extensions
    SELECT * FROM pg_extension WHERE extname IN ('vector', 'uuid-ossp');
EOSQL

echo "pgvector and uuid-ossp extensions installed successfully"
