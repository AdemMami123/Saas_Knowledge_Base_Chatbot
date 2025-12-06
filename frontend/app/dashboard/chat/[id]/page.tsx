'use client'

import ChatLayout from '@/app/components/ChatLayout'
import { useParams } from 'next/navigation'

export default function ConversationPage() {
  const params = useParams()
  const conversationId = params?.id as string

  return <ChatLayout conversationId={conversationId} />
}
