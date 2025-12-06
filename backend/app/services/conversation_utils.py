"""
Conversation utilities - title generation, summarization, search.
"""
import logging
from typing import List, Optional
from uuid import UUID
from sqlalchemy import select, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage

from app.db.models import Conversation, Message
from app.core.config import settings

logger = logging.getLogger(__name__)


class ConversationUtilities:
    """Utilities for conversation management"""
    
    def __init__(self, db: AsyncSession, tenant_id: UUID):
        self.db = db
        self.tenant_id = tenant_id
        self.llm = ChatGoogleGenerativeAI(
            model=settings.LLM_MODEL,
            google_api_key=settings.GOOGLE_API_KEY,
            temperature=0.3,  # Lower temperature for more focused titles
            convert_system_message_to_human=True
        )
    
    async def generate_conversation_title(
        self,
        conversation_id: UUID,
        max_length: int = 60
    ) -> str:
        """
        Generate a concise title for a conversation based on its messages.
        
        Args:
            conversation_id: Conversation ID
            max_length: Maximum title length
            
        Returns:
            Generated title string
        """
        try:
            # Get first few messages
            query = (
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.created_at.asc())
                .limit(6)  # First 3 exchanges
            )
            result = await self.db.execute(query)
            messages = result.scalars().all()
            
            if not messages:
                return "New Conversation"
            
            # Build context from messages
            context = "\n".join([
                f"{msg.role.upper()}: {msg.content[:200]}"
                for msg in messages
            ])
            
            prompt = f"""Based on this conversation, generate a concise, descriptive title (max {max_length} characters).
The title should capture the main topic or question.

Conversation:
{context}

Title (max {max_length} chars):"""
            
            response = await self.llm.ainvoke([HumanMessage(content=prompt)])
            title = response.content.strip().strip('"').strip("'")
            
            # Ensure max length
            if len(title) > max_length:
                title = title[:max_length-3] + "..."
            
            return title
            
        except Exception as e:
            logger.error(f"Error generating title: {str(e)}")
            # Fallback to first user message
            if messages:
                first_user_msg = next((m for m in messages if m.role == "user"), None)
                if first_user_msg:
                    return first_user_msg.content[:max_length]
            return "New Conversation"
    
    async def update_conversation_title(self, conversation_id: UUID):
        """
        Generate and update conversation title.
        
        Args:
            conversation_id: Conversation ID to update
        """
        try:
            title = await self.generate_conversation_title(conversation_id)
            
            # Update conversation
            query = (
                select(Conversation)
                .where(
                    and_(
                        Conversation.id == conversation_id,
                        Conversation.tenant_id == self.tenant_id
                    )
                )
            )
            result = await self.db.execute(query)
            conversation = result.scalar_one_or_none()
            
            if conversation:
                conversation.title = title
                await self.db.commit()
                logger.info(f"Updated conversation {conversation_id} title: {title}")
            
        except Exception as e:
            logger.error(f"Error updating conversation title: {str(e)}")
            await self.db.rollback()
    
    async def search_conversations(
        self,
        user_id: UUID,
        search_query: str,
        limit: int = 20
    ) -> List[Conversation]:
        """
        Search conversations by title or message content.
        
        Args:
            user_id: User ID
            search_query: Search query
            limit: Max results
            
        Returns:
            List of matching conversations
        """
        try:
            # Search in conversation titles
            title_matches = (
                select(Conversation)
                .where(
                    and_(
                        Conversation.tenant_id == self.tenant_id,
                        Conversation.user_id == user_id,
                        func.lower(Conversation.title).contains(search_query.lower())
                    )
                )
                .order_by(Conversation.updated_at.desc())
                .limit(limit)
            )
            
            # Search in message content
            message_matches = (
                select(Conversation)
                .join(Message, Conversation.id == Message.conversation_id)
                .where(
                    and_(
                        Conversation.tenant_id == self.tenant_id,
                        Conversation.user_id == user_id,
                        func.lower(Message.content).contains(search_query.lower())
                    )
                )
                .distinct()
                .order_by(Conversation.updated_at.desc())
                .limit(limit)
            )
            
            # Execute both queries
            title_result = await self.db.execute(title_matches)
            message_result = await self.db.execute(message_matches)
            
            # Combine results (remove duplicates)
            conversations = list(title_result.scalars().all())
            conv_ids = {c.id for c in conversations}
            
            for conv in message_result.scalars().all():
                if conv.id not in conv_ids:
                    conversations.append(conv)
                    if len(conversations) >= limit:
                        break
            
            return conversations
            
        except Exception as e:
            logger.error(f"Error searching conversations: {str(e)}")
            return []
    
    async def summarize_conversation(
        self,
        conversation_id: UUID,
        max_length: int = 500
    ) -> str:
        """
        Generate a summary of the conversation.
        
        Args:
            conversation_id: Conversation ID
            max_length: Maximum summary length
            
        Returns:
            Conversation summary
        """
        try:
            # Get all messages
            query = (
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.created_at.asc())
            )
            result = await self.db.execute(query)
            messages = result.scalars().all()
            
            if not messages:
                return "Empty conversation"
            
            # Build full conversation text
            conversation_text = "\n".join([
                f"{msg.role.upper()}: {msg.content}"
                for msg in messages
            ])
            
            prompt = f"""Provide a concise summary of this conversation (max {max_length} characters).
Include the main topics discussed and key points.

Conversation:
{conversation_text}

Summary:"""
            
            response = await self.llm.ainvoke([HumanMessage(content=prompt)])
            summary = response.content.strip()
            
            # Ensure max length
            if len(summary) > max_length:
                summary = summary[:max_length-3] + "..."
            
            return summary
            
        except Exception as e:
            logger.error(f"Error summarizing conversation: {str(e)}")
            return "Summary unavailable"
    
    async def export_conversation(
        self,
        conversation_id: UUID,
        format: str = "markdown"
    ) -> str:
        """
        Export conversation in specified format.
        
        Args:
            conversation_id: Conversation ID
            format: Export format ('markdown', 'json', 'text')
            
        Returns:
            Formatted conversation string
        """
        try:
            # Get conversation and messages
            conv_query = (
                select(Conversation)
                .where(
                    and_(
                        Conversation.id == conversation_id,
                        Conversation.tenant_id == self.tenant_id
                    )
                )
            )
            result = await self.db.execute(conv_query)
            conversation = result.scalar_one_or_none()
            
            if not conversation:
                return ""
            
            msg_query = (
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.created_at.asc())
            )
            result = await self.db.execute(msg_query)
            messages = result.scalars().all()
            
            if format == "markdown":
                output = f"# {conversation.title}\n\n"
                output += f"*Created: {conversation.created_at.strftime('%Y-%m-%d %H:%M')}*\n\n"
                output += "---\n\n"
                
                for msg in messages:
                    role = "🧑 **You**" if msg.role == "user" else "🤖 **Assistant**"
                    output += f"{role}:\n\n{msg.content}\n\n"
                    
                    if msg.role == "assistant" and msg.sources_data:
                        docs = msg.sources_data.get("chunks", [])
                        if docs:
                            output += "*Sources:* "
                            output += ", ".join([d.get("document_title", "Unknown") for d in docs])
                            output += "\n\n"
                    
                    output += "---\n\n"
                
                return output
            
            elif format == "json":
                import json
                data = {
                    "id": str(conversation.id),
                    "title": conversation.title,
                    "created_at": conversation.created_at.isoformat(),
                    "messages": [
                        {
                            "role": msg.role,
                            "content": msg.content,
                            "created_at": msg.created_at.isoformat(),
                            "sources": msg.sources_data
                        }
                        for msg in messages
                    ]
                }
                return json.dumps(data, indent=2)
            
            else:  # text format
                output = f"{conversation.title}\n"
                output += f"Created: {conversation.created_at.strftime('%Y-%m-%d %H:%M')}\n"
                output += "=" * 60 + "\n\n"
                
                for msg in messages:
                    role = "YOU" if msg.role == "user" else "ASSISTANT"
                    output += f"[{role}]\n{msg.content}\n\n"
                
                return output
                
        except Exception as e:
            logger.error(f"Error exporting conversation: {str(e)}")
            return ""
