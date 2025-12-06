import { useState, useEffect, useRef } from 'react'
import { apiClient } from '@/lib/api-client'
import { useChat } from '@/lib/hooks/useChat'
import type { ChatMessage, ChatResponse, ConversationResponse, StreamEvent } from '@/lib/types'
import { toast } from 'sonner'
import { Send, Loader, Download, Trash2, Filter, ChevronDown } from 'lucide-react'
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
  const [showDocumentFilter, setShowDocumentFilter] = useState(false)
  const [expandedSources, setExpandedSources] = useState<Record<string, boolean>>({})
  const messagesEndRef = useRef<HTMLDivElement>(null)
  
  const { isLoading, isStreaming, sendMessage, streamMessage, deleteConversation, exportConversation } = useChat()

  // Auto-scroll to bottom
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const toggleSources = (messageId: string) => {
    setExpandedSources((prev) => ({ ...prev, [messageId]: !prev[messageId] }))
  }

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
    <div className="flex flex-col h-screen bg-gradient-to-br from-blue-50 via-white to-indigo-50 overflow-hidden">
      {/* Modern Header - Fixed */}
      <div className="flex-shrink-0 border-b border-blue-100 bg-white/80 backdrop-blur-md shadow-sm">
        <div className="max-w-6xl mx-auto px-6 py-4 flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">
              {conversationTitle}
            </h1>
            {conversationId && <p className="text-xs text-slate-500 mt-1">ID: {conversationId.slice(0, 8)}...</p>}
          </div>
          <div className="flex gap-2 items-center">
            {conversationId && (
              <>
                <button
                  onClick={() => handleExport('markdown')}
                  className="p-2.5 text-slate-600 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition duration-200"
                  title="Export conversation"
                >
                  <Download size={20} />
                </button>
                <button
                  onClick={handleDelete}
                  className="p-2.5 text-slate-600 hover:text-red-600 hover:bg-red-50 rounded-lg transition duration-200"
                  title="Delete conversation"
                >
                  <Trash2 size={20} />
                </button>
              </>
            )}
          </div>
        </div>
      </div>

      {/* Messages Container - Flexible, Scrollable Content */}
      <div className="flex-1 overflow-y-auto min-h-0 bg-gradient-to-br from-blue-50 via-white to-indigo-50">
        <div className="max-w-6xl mx-auto w-full px-6 py-8">
          {messages.length === 0 ? (
            <div className="h-full flex items-center justify-center">
              <div className="text-center">
                <div className="mb-4 text-6xl">💬</div>
                <h2 className="text-3xl font-bold text-slate-900 mb-2">Start a conversation</h2>
                <p className="text-slate-600 max-w-md mx-auto">Ask questions about your documents. I'll search through them and provide answers with sources.</p>
              </div>
            </div>
          ) : (
            <>
              {messages.map((message, index) => (
                <div key={message.id} className={`mb-6 flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <div className="w-full max-w-2xl">
                    <div
                      className={`rounded-2xl px-5 py-4 transition-all duration-200 ${
                        message.role === 'user'
                          ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white ml-auto rounded-br-none shadow-md'
                          : 'bg-white text-slate-900 border border-blue-100 rounded-bl-none shadow-sm hover:shadow-md'
                      }`}
                    >
                      <p className="whitespace-pre-wrap break-words text-base leading-relaxed">{message.content}</p>

                      {/* Loading indicator for assistant messages */}
                      {message.role === 'assistant' && index === messages.length - 1 && isLoading && (
                        <div className="mt-3 flex items-center gap-2 text-blue-600">
                          <div className="flex gap-1">
                            <div className="w-2 h-2 rounded-full bg-blue-600 animate-bounce"></div>
                            <div className="w-2 h-2 rounded-full bg-blue-600 animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                            <div className="w-2 h-2 rounded-full bg-blue-600 animate-bounce" style={{ animationDelay: '0.4s' }}></div>
                          </div>
                          <span className="text-xs font-medium">AI is thinking...</span>
                        </div>
                      )}

                      {/* Sources with dropdown toggle */}
                      {message.role === 'assistant' && message.sources_data && Object.keys(message.sources_data).length > 0 && (
                        <div className="mt-4 pt-4 border-t border-blue-100">
                          <div className="flex items-center justify-between">
                            <p className="text-xs font-semibold text-slate-600 mb-2 flex items-center gap-1.5">
                              <span>📚</span>
                              <span>Sources ({Array.isArray(message.sources_data.chunks) ? message.sources_data.chunks.length : 0})</span>
                            </p>
                            <button
                              onClick={() => toggleSources(message.id)}
                              aria-expanded={!!expandedSources[message.id]}
                              className="text-xs text-blue-600 hover:text-blue-700 font-medium flex items-center gap-1"
                            >
                              <span>{expandedSources[message.id] ? 'Hide' : 'Show'}</span>
                              <ChevronDown className={`w-4 h-4 transition-transform ${expandedSources[message.id] ? 'rotate-180' : ''}`} />
                            </button>
                          </div>

                          {expandedSources[message.id] && (
                            <div className="space-y-2 mt-2">
                              {Array.isArray(message.sources_data.chunks)
                                ? message.sources_data.chunks.map((chunk: any, idx: number) => (
                                    <div key={idx} className="text-xs bg-blue-50/60 border border-blue-100 p-3 rounded-lg hover:bg-blue-50 transition">
                                      <p className="font-semibold text-slate-700">{chunk.document_title}</p>
                                      <p className="text-slate-600 mt-0.5">Section {chunk.chunk_index + 1}</p>
                                    </div>
                                  ))
                                : null}
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              ))}
              <div ref={messagesEndRef} />
            </>
          )}
        </div>
      </div>

      {/* Input Area - Fixed at Bottom */}
      <div className="flex-shrink-0 border-t border-blue-100 bg-white/80 backdrop-blur-md shadow-xl">
        <div className="max-w-6xl mx-auto px-6 py-6 w-full">
          {/* Document Filter Toggle */}
          {selectedDocumentIds.length > 0 && (
            <div className="mb-3 flex items-center justify-between bg-blue-50 border border-blue-200 rounded-lg px-3 py-2">
              <div className="flex items-center gap-2 text-sm">
                <Filter size={16} className="text-blue-600" />
                <span className="text-slate-700 font-medium">
                  Filtering {selectedDocumentIds.length} document{selectedDocumentIds.length > 1 ? 's' : ''}
                </span>
              </div>
              <button
                onClick={() => setSelectedDocumentIds([])}
                className="text-xs text-blue-600 hover:text-blue-700 font-semibold px-2 py-1 hover:bg-blue-100 rounded transition"
              >
                Clear
              </button>
            </div>
          )}

          {/* Document Filter Expandable */}
          {showDocumentFilter && (
            <div className="mb-4 pb-4 border-b border-blue-100">
              <DocumentSelector
                selectedDocumentIds={selectedDocumentIds}
                onSelectionChange={setSelectedDocumentIds}
              />
            </div>
          )}

          {/* Chat Input */}
          <div className="flex gap-3 items-end">
            <div className="flex-1">
              <div className="relative">
                <textarea
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  onKeyPress={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault()
                      handleSendMessage()
                    }
                  }}
                  placeholder="Ask a question about your documents... (Shift+Enter for new line)"
                  disabled={isLoading || isStreaming}
                  rows={1}
                  className="w-full px-5 py-3 border-2 border-blue-200 rounded-xl focus:outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-200 transition resize-none disabled:bg-slate-50 disabled:text-slate-500 disabled:border-slate-200"
                />
              </div>
            </div>

            <button
              onClick={() => setShowDocumentFilter(!showDocumentFilter)}
              title="Toggle document filter"
              className={`px-3 py-3 rounded-xl transition duration-200 flex items-center justify-center ${
                showDocumentFilter
                  ? 'bg-blue-100 text-blue-600 border border-blue-300'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              <Filter size={20} />
            </button>

            <button
              onClick={handleSendMessage}
              disabled={isLoading || !inputValue.trim() || isStreaming}
              className="px-6 py-3 bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-xl hover:from-blue-700 hover:to-indigo-700 disabled:from-slate-300 disabled:to-slate-300 transition duration-200 flex items-center gap-2 font-semibold shadow-md hover:shadow-lg disabled:shadow-none"
            >
              {isLoading ? <Loader size={20} className="animate-spin" /> : <Send size={20} />}
              <span className="hidden sm:inline">Send</span>
            </button>
          </div>
          
          <p className="text-xs text-slate-500 mt-2 ml-1">
            💡 Press Enter to send, Shift+Enter for new line, click filter icon to select documents
          </p>
        </div>
      </div>
    </div>
  )
}

export default ChatPage
