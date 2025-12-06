import { useState, useEffect, useRef } from 'react'
import { apiClient } from '@/lib/api-client'
import { useChat } from '@/lib/hooks/useChat'
import type { ChatMessage, ChatResponse, ConversationResponse, StreamEvent } from '@/lib/types'
import { toast } from 'sonner'
import { Send, Loader, RefreshCw, Download, Trash2 } from 'lucide-react'
import { DocumentSelector } from './DocumentSelector'

interface ChatPageProps {
  conversationId?: string
  documentIds?: string[]
}

export function ChatPage({ conversationId: initialConversationId, documentIds: initialDocumentIds = [] }: ChatPageProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [inputValue, setInputValue] = useState('')
  const [conversationId, setConversationId] = useState<string | null>(initialConversationId || null)
  const [conversationTitle, setConversationTitle] = useState<string>('New Conversation')
  const [selectedDocumentIds, setSelectedDocumentIds] = useState<string[]>(initialDocumentIds)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  
  const { isLoading, isStreaming, sendMessage, streamMessage, deleteConversation, exportConversation } = useChat()

  // Auto-scroll to bottom
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  // Load conversation if ID provided
  useEffect(() => {
    if (initialConversationId) {
      loadConversation(initialConversationId)
    }
  }, [initialConversationId])

  const loadConversation = async (convId: string) => {
    try {
      const conversation = await apiClient.getConversation(convId)
      setMessages(
        conversation.messages.map((msg) => ({
          ...msg,
          id: `${convId}-${msg.role}-${msg.created_at}`,
        }))
      )
      setConversationTitle(conversation.title)
      setConversationId(convId)
    } catch (error) {
      toast.error('Failed to load conversation')
      console.error(error)
    }
  }

  const handleSendMessage = async () => {
    if (!inputValue.trim()) return

    const userMessage = inputValue
    setInputValue('')

    try {
      // Add user message to UI
      const userChatMessage: ChatMessage = {
        id: `user-${Date.now()}`,
        conversation_id: conversationId || '',
        role: 'user',
        content: userMessage,
        created_at: new Date().toISOString(),
      }
      setMessages((prev) => [...prev, userChatMessage])

      // Send to backend
      const response = await sendMessage(userMessage, conversationId || undefined, selectedDocumentIds.length > 0 ? selectedDocumentIds : undefined)
      
      if (!response) return

      // Update conversation ID if new
      if (!conversationId) {
        setConversationId(response.id)
        setConversationTitle(response.question.substring(0, 60))
      }

      // Add assistant message
      const assistantMessage: ChatMessage = {
        id: `assistant-${Date.now()}`,
        conversation_id: response.id,
        role: 'assistant',
        content: response.answer,
        sources_data: { chunks: response.sources },
        created_at: response.created_at,
      }
      setMessages((prev) => [...prev, assistantMessage])

      // Show sources
      if (response.sources.length > 0) {
        toast.info(`Found ${response.sources.length} relevant documents`)
      }
    } catch (error) {
      toast.error('Failed to send message')
      console.error(error)
    }
  }

  const handleStream = async () => {
    if (!inputValue.trim()) return

    const userMessage = inputValue
    setInputValue('')

    try {
      // Add user message
      const userChatMessage: ChatMessage = {
        id: `user-${Date.now()}`,
        conversation_id: conversationId || '',
        role: 'user',
        content: userMessage,
        created_at: new Date().toISOString(),
      }
      setMessages((prev) => [...prev, userChatMessage])

      let streamedContent = ''
      let sources: any[] = []
      let newConvId = conversationId

      // Create response placeholder
      const assistantMessage: ChatMessage = {
        id: `assistant-${Date.now()}`,
        conversation_id: newConvId || '',
        role: 'assistant',
        content: '',
        created_at: new Date().toISOString(),
      }
      const messageIndex = messages.length + 1
      setMessages((prev) => [...prev, assistantMessage])

      // Stream response
      const success = await streamMessage(
        userMessage,
        (token) => {
          streamedContent += token
          setMessages((prev) => {
            const updated = [...prev]
            if (updated.length > messageIndex) {
              updated[messageIndex].content = streamedContent
            }
            return updated
          })
        },
        (newSources) => {
          sources = newSources
        },
        (convId) => {
          newConvId = convId
          setConversationId(convId)
          if (!conversationId) {
            setConversationTitle(userMessage.substring(0, 60))
          }
        },
        conversationId || undefined,
        selectedDocumentIds.length > 0 ? selectedDocumentIds : undefined
      )

      if (success && sources.length > 0) {
        setMessages((prev) => {
          const updated = [...prev]
          if (updated.length > messageIndex) {
            updated[messageIndex].sources_data = { chunks: sources }
          }
          return updated
        })
        toast.info(`Found ${sources.length} relevant documents`)
      }
    } catch (error) {
      toast.error('Streaming failed')
      console.error(error)
    }
  }

  const handleExport = async (format: 'markdown' | 'json' = 'markdown') => {
    if (!conversationId) {
      toast.error('No conversation to export')
      return
    }

    const success = await exportConversation(conversationId, format)
    if (success) {
      toast.success('Conversation exported')
    }
  }

  const handleDelete = async () => {
    if (!conversationId) return

    if (!confirm('Delete this conversation? This action cannot be undone.')) return

    const success = await deleteConversation(conversationId)
    if (success) {
      setMessages([])
      setConversationId(null)
      setConversationTitle('New Conversation')
    }
  }

  return (
    <div className="flex flex-col h-screen bg-gradient-to-br from-slate-50 to-slate-100">
      {/* Header */}
      <div className="border-b border-slate-200 bg-white shadow-sm">
        <div className="max-w-4xl mx-auto px-6 py-4 flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">{conversationTitle}</h1>
            {conversationId && <p className="text-sm text-slate-500 mt-1">ID: {conversationId.slice(0, 8)}...</p>}
          </div>
          <div className="flex gap-2">
            {conversationId && (
              <>
                <button
                  onClick={() => handleExport('markdown')}
                  className="p-2 text-slate-600 hover:bg-slate-100 rounded-lg transition"
                  title="Export as Markdown"
                >
                  <Download size={20} />
                </button>
                <button
                  onClick={handleDelete}
                  className="p-2 text-red-600 hover:bg-red-50 rounded-lg transition"
                  title="Delete conversation"
                >
                  <Trash2 size={20} />
                </button>
              </>
            )}
          </div>
        </div>
      </div>

      {/* Messages Container */}
      <div className="flex-1 overflow-y-auto max-w-4xl mx-auto w-full px-6 py-6">
        {messages.length === 0 ? (
          <div className="h-full flex items-center justify-center text-center">
            <div>
              <h2 className="text-2xl font-semibold text-slate-900 mb-2">Start a conversation</h2>
              <p className="text-slate-600">Ask questions about your documents. I'll search through them and provide answers with sources.</p>
            </div>
          </div>
        ) : (
          <>
            {messages.map((message) => (
              <div key={message.id} className={`mb-6 flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div
                  className={`max-w-2xl rounded-lg px-4 py-3 ${
                    message.role === 'user'
                      ? 'bg-blue-600 text-white rounded-br-none'
                      : 'bg-white text-slate-900 border border-slate-200 rounded-bl-none'
                  }`}
                >
                  <p className="whitespace-pre-wrap break-words">{message.content}</p>

                  {/* Sources */}
                  {message.role === 'assistant' && message.sources_data && Object.keys(message.sources_data).length > 0 && (
                    <div className="mt-3 pt-3 border-t border-slate-200">
                      <p className="text-xs font-semibold text-slate-600 mb-2">📚 Sources:</p>
                      <div className="space-y-2">
                        {Array.isArray(message.sources_data.chunks)
                          ? message.sources_data.chunks.map((chunk: any, idx: number) => (
                              <div key={idx} className="text-xs bg-slate-50 p-2 rounded">
                                <p className="font-medium text-slate-700">{chunk.document_title}</p>
                                <p className="text-slate-600">Chunk {chunk.chunk_index + 1}</p>
                              </div>
                            ))
                          : null}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ))}
            <div ref={messagesEndRef} />
          </>
        )}
      </div>

      {/* Input Area */}
      <div className="border-t border-slate-200 bg-white">
        <div className="max-w-4xl mx-auto px-6 py-6">
          {/* Document Filter */}
          <div className="mb-4">
            <label className="block text-sm font-medium text-slate-700 mb-2">
              Filter by Documents (optional)
            </label>
            <DocumentSelector
              selectedDocumentIds={selectedDocumentIds}
              onSelectionChange={setSelectedDocumentIds}
            />
            <p className="text-xs text-slate-500 mt-1.5">
              {selectedDocumentIds.length === 0
                ? '🔍 No filter applied - searching across all your documents'
                : `🎯 Searching only within ${selectedDocumentIds.length} selected document${selectedDocumentIds.length > 1 ? 's' : ''}`}
            </p>
          </div>

          {/* Chat Input */}
          <div className="flex gap-3">
            <input
              type="text"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && !e.shiftKey && handleSendMessage()}
              placeholder="Ask a question about your documents..."
              disabled={isLoading || isStreaming}
              className="flex-1 px-4 py-3 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-slate-50 disabled:text-slate-500"
            />
            <button
              onClick={handleSendMessage}
              disabled={isLoading || !inputValue.trim() || isStreaming}
              className="px-4 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-slate-300 transition flex items-center gap-2 font-medium"
            >
              {isLoading ? <Loader size={20} className="animate-spin" /> : <Send size={20} />}
              Send
            </button>
            <button
              onClick={handleStream}
              disabled={isStreaming || !inputValue.trim() || isLoading}
              className="px-4 py-3 bg-emerald-600 text-white rounded-lg hover:bg-emerald-700 disabled:bg-slate-300 transition flex items-center gap-2 font-medium"
              title="Stream response in real-time"
            >
              {isStreaming ? <Loader size={20} className="animate-spin" /> : <RefreshCw size={20} />}
              Stream
            </button>
          </div>
          <p className="text-xs text-slate-500 mt-2">
            💡 Tip: Press Enter to send, use "Stream" button for real-time responses
          </p>
        </div>
      </div>
    </div>
  )
}

export default ChatPage
