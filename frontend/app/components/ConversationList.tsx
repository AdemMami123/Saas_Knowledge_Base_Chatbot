import { useState, useEffect } from 'react'
import { apiClient } from '@/lib/api-client'
import type { ConversationResponse } from '@/lib/types'
import { toast } from 'sonner'
import { Plus, Search, ChevronDown, MessageSquare, Trash2, Download } from 'lucide-react'
import Link from 'next/link'

interface ConversationListProps {
  currentConversationId?: string
  onSelectConversation: (id: string) => void
  onNewConversation: () => void
}

export function ConversationList({ currentConversationId, onSelectConversation, onNewConversation }: ConversationListProps) {
  const [conversations, setConversations] = useState<ConversationResponse[]>([])
  const [filteredConversations, setFilteredConversations] = useState<ConversationResponse[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [isExpanded, setIsExpanded] = useState(true)

  // Load conversations on mount
  useEffect(() => {
    loadConversations()
  }, [])

  // Filter conversations based on search
  useEffect(() => {
    if (searchQuery.trim()) {
      setFilteredConversations(
        conversations.filter((conv) =>
          conv.title.toLowerCase().includes(searchQuery.toLowerCase())
        )
      )
    } else {
      setFilteredConversations(conversations)
    }
  }, [searchQuery, conversations])

  const loadConversations = async () => {
    try {
      setIsLoading(true)
      const convs = await apiClient.getConversations(0, 50)
      setConversations(Array.isArray(convs) ? convs : [])
    } catch (error) {
      toast.error('Failed to load conversations')
      console.error(error)
      setConversations([])
    } finally {
      setIsLoading(false)
    }
  }

  const handleSearch = async () => {
    if (!searchQuery.trim()) {
      loadConversations()
      return
    }

    try {
      setIsLoading(true)
      const results = await apiClient.searchConversations(searchQuery, 20)
      setConversations(Array.isArray(results) ? results : [])
    } catch (error) {
      toast.error('Search failed')
      console.error(error)
      setConversations([])
    } finally {
      setIsLoading(false)
    }
  }

  const handleDelete = async (e: React.MouseEvent, convId: string) => {
    e.preventDefault()
    e.stopPropagation()

    if (!confirm('Delete this conversation?')) return

    try {
      await apiClient.deleteConversation(convId)
      setConversations((prev) => prev.filter((c) => c.id !== convId))
      toast.success('Conversation deleted')
    } catch (error) {
      toast.error('Failed to delete conversation')
      console.error(error)
    }
  }

  const handleExport = async (e: React.MouseEvent, convId: string) => {
    e.preventDefault()
    e.stopPropagation()

    try {
      const content = await apiClient.exportConversation(convId, 'markdown')
      const blob = new Blob([content], { type: 'text/plain' })
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `conversation-${convId.slice(0, 8)}.md`
      a.click()
      toast.success('Exported')
    } catch (error) {
      toast.error('Export failed')
      console.error(error)
    }
  }

  return (
    <aside className={`${isExpanded ? 'w-80' : 'w-20'} transition-all duration-300 border-r border-slate-200 bg-white flex flex-col`}>
      {/* Header */}
      <div className="p-4 border-b border-slate-200">
        <div className="flex items-center justify-between mb-4">
          <h2 className={`font-bold text-slate-900 ${!isExpanded && 'hidden'}`}>Conversations</h2>
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="p-1 hover:bg-slate-100 rounded transition"
          >
            <ChevronDown size={20} className={`transform transition-transform ${!isExpanded && 'rotate-180'}`} />
          </button>
        </div>

        {isExpanded && (
          <button
            onClick={onNewConversation}
            className="w-full flex items-center gap-2 px-3 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition font-medium"
          >
            <Plus size={18} />
            New Chat
          </button>
        )}
      </div>

      {/* Search */}
      {isExpanded && (
        <div className="p-4 border-b border-slate-200">
          <div className="flex gap-2">
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
              placeholder="Search..."
              className="flex-1 px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <button
              onClick={handleSearch}
              disabled={isLoading}
              className="p-2 hover:bg-slate-100 rounded-lg transition disabled:opacity-50"
            >
              <Search size={18} />
            </button>
          </div>
        </div>
      )}

      {/* Conversation List */}
      <div className="flex-1 overflow-y-auto">
        {isLoading ? (
          <div className="p-4 text-center text-slate-500">
            <p className="text-sm">Loading...</p>
          </div>
        ) : filteredConversations.length === 0 ? (
          <div className={`p-4 text-center text-slate-500 ${!isExpanded && 'hidden'}`}>
            <p className="text-sm">No conversations yet</p>
          </div>
        ) : (
          <div className="p-2 space-y-1">
            {filteredConversations.map((conv) => (
              <button
                key={conv.id}
                onClick={() => onSelectConversation(conv.id)}
                className={`w-full text-left px-3 py-3 rounded-lg transition flex items-start gap-3 group ${
                  currentConversationId === conv.id
                    ? 'bg-blue-50 border border-blue-200'
                    : 'hover:bg-slate-100 border border-transparent'
                }`}
              >
                <MessageSquare size={18} className="text-slate-600 flex-shrink-0 mt-1" />
                <div className="flex-1 min-w-0">
                  {isExpanded && (
                    <>
                      <p className="font-medium text-slate-900 truncate text-sm">{conv.title}</p>
                      <p className="text-xs text-slate-500">
                        {new Date(conv.updated_at).toLocaleDateString()}
                      </p>
                    </>
                  )}
                </div>
                {isExpanded && (
                  <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition flex-shrink-0">
                    <button
                      onClick={(e) => handleExport(e, conv.id)}
                      className="p-1 hover:bg-slate-200 rounded transition"
                      title="Export"
                    >
                      <Download size={14} className="text-slate-600" />
                    </button>
                    <button
                      onClick={(e) => handleDelete(e, conv.id)}
                      className="p-1 hover:bg-red-100 rounded transition"
                      title="Delete"
                    >
                      <Trash2 size={14} className="text-red-600" />
                    </button>
                  </div>
                )}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Footer */}
      {isExpanded && (
        <div className="p-4 border-t border-slate-200 text-xs text-slate-500">
          <p>💡 Click a conversation to open it</p>
        </div>
      )}
    </aside>
  )
}

export default ConversationList
