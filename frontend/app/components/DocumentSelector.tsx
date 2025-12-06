import { useState, useEffect, useRef } from 'react'
import { apiClient } from '@/lib/api-client'
import type { Document } from '@/lib/types'
import { X, ChevronDown, FileText, Search } from 'lucide-react'

interface DocumentSelectorProps {
  selectedDocumentIds: string[]
  onSelectionChange: (documentIds: string[]) => void
  className?: string
}

export function DocumentSelector({
  selectedDocumentIds,
  onSelectionChange,
  className = '',
}: DocumentSelectorProps) {
  const [documents, setDocuments] = useState<Document[]>([])
  const [isOpen, setIsOpen] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')
  const [loading, setLoading] = useState(true)
  const dropdownRef = useRef<HTMLDivElement>(null)

  // Fetch documents on mount
  useEffect(() => {
    const fetchDocuments = async () => {
      try {
        setLoading(true)
        const response = await apiClient.getDocuments(0, 1000)
        setDocuments(response.documents || [])
      } catch (error) {
        console.error('Failed to fetch documents:', error)
      } finally {
        setLoading(false)
      }
    }

    fetchDocuments()
  }, [])

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false)
      }
    }

    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside)
    }

    return () => {
      document.removeEventListener('mousedown', handleClickOutside)
    }
  }, [isOpen])

  const toggleDocument = (documentId: string) => {
    const isSelected = selectedDocumentIds.includes(documentId)
    if (isSelected) {
      onSelectionChange(selectedDocumentIds.filter((id) => id !== documentId))
    } else {
      onSelectionChange([...selectedDocumentIds, documentId])
    }
  }

  const removeDocument = (documentId: string, e: React.MouseEvent) => {
    e.stopPropagation()
    onSelectionChange(selectedDocumentIds.filter((id) => id !== documentId))
  }

  const clearAll = (e: React.MouseEvent) => {
    e.stopPropagation()
    onSelectionChange([])
  }

  // Filter documents based on search term
  const filteredDocuments = documents.filter((doc) =>
    doc.title.toLowerCase().includes(searchTerm.toLowerCase())
  )

  // Get selected documents for display
  const selectedDocuments = documents.filter((doc) =>
    selectedDocumentIds.includes(doc.id)
  )

  return (
    <div ref={dropdownRef} className={`relative ${className}`}>
      {/* Compact Selector Button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full px-3 py-2.5 bg-white border-2 border-blue-200 rounded-xl hover:border-blue-400 focus:outline-none focus:ring-2 focus:ring-blue-300 transition flex items-center justify-between gap-2"
      >
        <div className="flex items-center gap-2 flex-1 min-w-0">
          <FileText size={16} className="text-blue-600 flex-shrink-0" />
          <div className="flex-1 min-w-0">
            {selectedDocumentIds.length === 0 ? (
              <span className="text-slate-600 text-sm font-medium">All documents</span>
            ) : (
              <span className="text-sm font-medium text-blue-600">
                {selectedDocumentIds.length} selected
              </span>
            )}
          </div>
        </div>
        <ChevronDown
          size={16}
          className={`text-blue-600 transition-transform flex-shrink-0 ${isOpen ? 'rotate-180' : ''}`}
        />
      </button>

      {/* Dropdown Menu */}
      {isOpen && (
        <div className="absolute z-50 w-full mt-2 bg-white border-2 border-blue-200 rounded-xl shadow-2xl max-h-80 overflow-hidden">
          {/* Search Input */}
          <div className="p-3 border-b border-blue-100 bg-blue-50/50">
            <div className="relative">
              <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Search documents..."
                className="w-full pl-8 pr-3 py-2 border border-blue-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-300 text-sm"
                onClick={(e) => e.stopPropagation()}
              />
            </div>
          </div>

          {/* Document List */}
          <div className="max-h-56 overflow-y-auto">
            {loading ? (
              <div className="p-4 text-center text-slate-500 text-sm">Loading documents...</div>
            ) : filteredDocuments.length === 0 ? (
              <div className="p-4 text-center text-slate-500 text-sm">
                {searchTerm ? 'No documents found' : 'No documents available'}
              </div>
            ) : (
              <div className="py-1">
                {filteredDocuments.map((doc) => {
                  const isSelected = selectedDocumentIds.includes(doc.id)
                  return (
                    <button
                      key={doc.id}
                      onClick={() => toggleDocument(doc.id)}
                      className={`w-full px-3 py-2 text-left hover:bg-blue-50 transition flex items-center gap-2.5 text-sm ${
                        isSelected ? 'bg-blue-100/60 border-l-4 border-blue-600' : 'border-l-4 border-transparent'
                      }`}
                    >
                      <div
                        className={`flex-shrink-0 w-4 h-4 border-2 rounded-md flex items-center justify-center transition ${
                          isSelected
                            ? 'bg-blue-600 border-blue-600'
                            : 'border-slate-300 hover:border-blue-400'
                        }`}
                      >
                        {isSelected && (
                          <svg
                            className="w-3 h-3 text-white"
                            fill="none"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth="3"
                            viewBox="0 0 24 24"
                            stroke="currentColor"
                          >
                            <path d="M5 13l4 4L19 7"></path>
                          </svg>
                        )}
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="font-medium text-slate-900 truncate text-sm">
                          {doc.title.length > 40 ? `${doc.title.substring(0, 40)}...` : doc.title}
                        </div>
                        <div className="text-xs text-slate-500">
                          {new Date(doc.created_at).toLocaleDateString()}
                        </div>
                      </div>
                    </button>
                  )
                })}
              </div>
            )}
          </div>

          {/* Footer */}
          {filteredDocuments.length > 0 && (
            <div className="p-2.5 border-t border-blue-100 bg-blue-50/50 flex justify-between items-center">
              <span className="text-xs text-slate-600">
                {selectedDocumentIds.length === 0
                  ? 'No filter'
                  : `${selectedDocumentIds.length}/${documents.length} selected`}
              </span>
              {selectedDocumentIds.length > 0 && (
                <button
                  onClick={clearAll}
                  className="text-xs text-blue-600 hover:text-blue-700 font-semibold hover:bg-blue-200/50 px-2 py-1 rounded transition"
                >
                  Clear
                </button>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
