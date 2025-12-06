import { useState, useCallback } from 'react'
import { apiClient } from '@/lib/api-client'
import type { ChatResponse, ConversationResponse, StreamEvent } from '@/lib/types'
import { toast } from 'sonner'

export function useChat() {
  const [isLoading, setIsLoading] = useState(false)
  const [isStreaming, setIsStreaming] = useState(false)

  const sendMessage = useCallback(
    async (question: string, conversationId?: string, documentIds?: string[]): Promise<ChatResponse | null> => {
      setIsLoading(true)
      try {
        const response = await apiClient.chatWithRAG({
          question,
          conversation_id: conversationId,
          document_ids: documentIds,
        })
        return response
      } catch (error) {
        toast.error('Failed to send message')
        console.error(error)
        return null
      } finally {
        setIsLoading(false)
      }
    },
    []
  )

  const streamMessage = useCallback(
    async (
      question: string,
      onToken: (token: string) => void,
      onSources: (sources: any[]) => void,
      onConversationId: (id: string) => void,
      conversationId?: string,
      documentIds?: string[]
    ): Promise<boolean> => {
      setIsStreaming(true)
      try {
        const response = await fetch(
          `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/chat/stream`,
          {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'Authorization': `Bearer ${typeof window !== 'undefined' ? localStorage.getItem('access_token') : ''}`,
            },
            body: JSON.stringify({
              question,
              conversation_id: conversationId,
              document_ids: documentIds,
            }),
          }
        )

        if (!response.ok) {
          throw new Error(`Stream failed: ${response.statusText}`)
        }

        const reader = response.body?.getReader()
        const decoder = new TextDecoder()

        if (!reader) {
          throw new Error('Unable to read stream')
        }

        let buffer = ''

        while (true) {
          const { done, value } = await reader.read()
          if (done) break

          buffer += decoder.decode(value, { stream: true })
          const lines = buffer.split('\n')
          buffer = lines.pop() || ''

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const event = JSON.parse(line.slice(6)) as StreamEvent

                switch (event.type) {
                  case 'token':
                    onToken(event.content as string)
                    break
                  case 'sources':
                    onSources(event.content as any[])
                    break
                  case 'conversation_id':
                    onConversationId(event.content as string)
                    break
                  case 'done':
                    return true
                  case 'error':
                    toast.error(event.content as string)
                    return false
                }
              } catch (e) {
                // Skip non-JSON lines
              }
            }
          }
        }

        return true
      } catch (error) {
        toast.error('Streaming failed')
        console.error(error)
        return false
      } finally {
        setIsStreaming(false)
      }
    },
    []
  )

  const getConversations = useCallback(async (skip = 0, limit = 50) => {
    try {
      return await apiClient.getConversations(skip, limit)
    } catch (error) {
      toast.error('Failed to load conversations')
      console.error(error)
      return []
    }
  }, [])

  const searchConversations = useCallback(async (query: string, limit = 20) => {
    try {
      return await apiClient.searchConversations(query, limit)
    } catch (error) {
      toast.error('Search failed')
      console.error(error)
      return []
    }
  }, [])

  const deleteConversation = useCallback(async (conversationId: string) => {
    try {
      await apiClient.deleteConversation(conversationId)
      toast.success('Conversation deleted')
      return true
    } catch (error) {
      toast.error('Failed to delete conversation')
      console.error(error)
      return false
    }
  }, [])

  const exportConversation = useCallback(
    async (conversationId: string, format: 'markdown' | 'json' | 'text' = 'markdown') => {
      try {
        const content = await apiClient.exportConversation(conversationId, format)
        const blob = new Blob([content], { type: 'text/plain' })
        const url = window.URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = `conversation-${conversationId.slice(0, 8)}.${format}`
        a.click()
        toast.success('Conversation exported')
        return true
      } catch (error) {
        toast.error('Export failed')
        console.error(error)
        return false
      }
    },
    []
  )

  return {
    isLoading,
    isStreaming,
    sendMessage,
    streamMessage,
    getConversations,
    searchConversations,
    deleteConversation,
    exportConversation,
  }
}
