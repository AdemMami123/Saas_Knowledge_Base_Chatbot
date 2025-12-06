from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Enum, Text, Boolean, Float, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector
import uuid
import enum
from app.db.session import Base


class UserRole(str, enum.Enum):
    """User roles within a tenant"""
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"


class DocumentStatus(str, enum.Enum):
    """Document processing status"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class PlanType(str, enum.Enum):
    """Subscription plan types"""
    FREE = "free"
    STARTER = "starter"
    PRO = "pro"


class Plan(Base):
    """Subscription plan model"""
    __tablename__ = "plans"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, unique=True, nullable=False)  # free, starter, pro
    max_documents = Column(Integer, nullable=False)
    max_storage_mb = Column(Integer, nullable=False)
    max_messages_per_month = Column(Integer, nullable=False)
    max_members = Column(Integer, nullable=False)
    price_monthly = Column(Float, nullable=False)
    price_yearly = Column(Float, nullable=False)
    features = Column(JSONB)  # Additional features as JSON
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    tenants = relationship("Tenant", back_populates="plan")


class User(Base):
    """User model - represents individual users across all tenants"""
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String)  # Nullable for OAuth users
    full_name = Column(String)
    auth_provider = Column(String)  # google, github, email
    auth_provider_id = Column(String)  # ID from OAuth provider
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    memberships = relationship("Membership", back_populates="user")
    conversations = relationship("Conversation", back_populates="user")


class Tenant(Base):
    """Tenant model - represents workspaces/organizations"""
    __tablename__ = "tenants"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    slug = Column(String, unique=True, index=True, nullable=False)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("plans.id"), nullable=False)
    active_until = Column(DateTime)  # Subscription end date
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    plan = relationship("Plan", back_populates="tenants")
    memberships = relationship("Membership", back_populates="tenant")
    documents = relationship("Document", back_populates="tenant")
    conversations = relationship("Conversation", back_populates="tenant")
    usage_events = relationship("UsageEvent", back_populates="tenant")


class Membership(Base):
    """Many-to-many relationship between users and tenants with roles"""
    __tablename__ = "memberships"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    role = Column(String, default="MEMBER", nullable=False)  # MEMBER, ADMIN, OWNER
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="memberships")
    tenant = relationship("Tenant", back_populates="memberships")

    # Indexes
    __table_args__ = (
        Index('ix_memberships_user_tenant', 'user_id', 'tenant_id', unique=True),
    )


class Document(Base):
    """Document model - stores metadata about uploaded documents"""
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    title = Column(String, nullable=False)
    type = Column(String, nullable=False)  # pdf, docx, txt, url, etc.
    storage_path = Column(String)  # S3 path or URL
    file_size = Column(Integer)  # in bytes
    status = Column(String, default=DocumentStatus.PENDING.value)  # Store as VARCHAR
    error_message = Column(Text)
    chunk_count = Column(Integer, default=0)
    uploaded_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    tenant = relationship("Tenant", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index("idx_documents_tenant", "tenant_id"),
        Index("idx_documents_status", "status"),
    )


class DocumentChunk(Base):
    """Document chunk model - stores text chunks for documents"""
    __tablename__ = "document_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    chunk_metadata = Column(JSONB)  # page number, section, etc.
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    document = relationship("Document", back_populates="chunks")
    embedding = relationship("Embedding", back_populates="chunk", uselist=False)

    # Indexes
    __table_args__ = (
        Index('ix_chunks_document', 'document_id', 'chunk_index'),
        Index('ix_chunks_tenant', 'tenant_id'),
    )


class Embedding(Base):
    """Embedding model - stores vector embeddings for chunks"""
    __tablename__ = "embeddings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    chunk_id = Column(UUID(as_uuid=True), ForeignKey("document_chunks.id"), nullable=False, unique=True)
    embedding = Column(Vector(1536), nullable=False)  # OpenAI text-embedding-3-small
    model_name = Column(String, default="text-embedding-3-small")
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    chunk = relationship("DocumentChunk", back_populates="embedding")

    # Indexes for vector similarity search
    __table_args__ = (
        Index(
            'ix_embeddings_vector',
            'embedding',
            postgresql_using='ivfflat',
            postgresql_with={'lists': 100},
            postgresql_ops={'embedding': 'vector_cosine_ops'}
        ),
    )


class Conversation(Base):
    """Conversation model - chat sessions between users and the AI"""
    __tablename__ = "conversations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    title = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    tenant = relationship("Tenant", back_populates="conversations")
    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index('ix_conversations_tenant_user', 'tenant_id', 'user_id'),
    )


class Message(Base):
    """Message model - individual messages in a conversation"""
    __tablename__ = "messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"), nullable=False)
    role = Column(String, nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    sources_data = Column(JSONB)  # Array of source document references
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    conversation = relationship("Conversation", back_populates="messages")

    # Indexes
    __table_args__ = (
        Index('ix_messages_conversation', 'conversation_id', 'created_at'),
    )


class UsageEvent(Base):
    """Usage tracking for billing and analytics"""
    __tablename__ = "usage_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    type = Column(String, nullable=False)  # document_upload, message_sent, storage_used
    amount = Column(Integer, nullable=False)  # Quantity (bytes, count, etc.)
    event_metadata = Column(JSONB)  # Additional context
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    tenant = relationship("Tenant", back_populates="usage_events")

    # Indexes
    __table_args__ = (
        Index('ix_usage_tenant_type_date', 'tenant_id', 'type', 'created_at'),
    )
