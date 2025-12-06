'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import ChatPage from './ChatPage'
import ConversationList from './ConversationList'

interface ChatLayoutProps {
  conversationId?: string
  documentIds?: string[]
}

export function ChatLayout({ conversationId, documentIds = [] }: ChatLayoutProps) {
  const router = useRouter()
  const [selectedConversationId, setSelectedConversationId] = useState<string | undefined>(conversationId)

  const handleSelectConversation = (convId: string) => {
    setSelectedConversationId(convId)
    router.push(`/dashboard/chat/${convId}`)
  }

  const handleNewConversation = () => {
    setSelectedConversationId(undefined)
    router.push('/dashboard/chat')
  }

  return (
    <div className="flex h-screen">
      <ConversationList
        currentConversationId={selectedConversationId}
        onSelectConversation={handleSelectConversation}
        onNewConversation={handleNewConversation}
      />
      <ChatPage conversationId={selectedConversationId} documentIds={documentIds} />
    </div>
  )
}

export default ChatLayout
