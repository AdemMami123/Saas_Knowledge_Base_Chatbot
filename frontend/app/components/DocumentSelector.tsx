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
      {/* Selector Button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full px-4 py-3 bg-white border border-slate-300 rounded-lg hover:border-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500 transition flex items-center justify-between"
      >
        <div className="flex items-center gap-2 flex-1 min-w-0">
          <FileText size={18} className="text-slate-500 flex-shrink-0" />
          <div className="flex-1 min-w-0 flex items-center gap-2 flex-wrap">
            {selectedDocumentIds.length === 0 ? (
              <span className="text-slate-500 text-sm">Search all documents</span>
            ) : (
              <>
                <span className="text-sm text-slate-700 flex-shrink-0">
                  {selectedDocumentIds.length} selected:
                </span>
                <div className="flex gap-1 flex-wrap">
                  {selectedDocuments.slice(0, 2).map((doc) => (
                    <span
                      key={doc.id}
                      className="inline-flex items-center gap-1 px-2 py-0.5 bg-blue-100 text-blue-700 rounded text-xs font-medium"
                    >
                      {doc.title.length > 20 ? `${doc.title.substring(0, 20)}...` : doc.title}
                      <button
                        onClick={(e) => removeDocument(doc.id, e)}
                        className="hover:bg-blue-200 rounded-full p-0.5"
                      >
                        <X size={12} />
                      </button>
                    </span>
                  ))}
                  {selectedDocumentIds.length > 2 && (
                    <span className="text-xs text-slate-500 px-2 py-0.5">
                      +{selectedDocumentIds.length - 2} more
                    </span>
                  )}
                </div>
              </>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2 flex-shrink-0">
          {selectedDocumentIds.length > 0 && (
            <button
              onClick={clearAll}
              className="text-xs text-slate-500 hover:text-slate-700 px-2 py-1 rounded hover:bg-slate-100"
            >
              Clear
            </button>
          )}
          <ChevronDown
            size={18}
            className={`text-slate-500 transition-transform ${isOpen ? 'rotate-180' : ''}`}
          />
        </div>
      </button>

      {/* Dropdown Menu */}
      {isOpen && (
        <div className="absolute z-50 w-full mt-2 bg-white border border-slate-300 rounded-lg shadow-lg max-h-96 overflow-hidden">
          {/* Search Input */}
          <div className="p-3 border-b border-slate-200">
            <div className="relative">
              <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Search documents..."
                className="w-full pl-9 pr-3 py-2 border border-slate-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
                onClick={(e) => e.stopPropagation()}
              />
            </div>
          </div>

          {/* Document List */}
          <div className="max-h-64 overflow-y-auto">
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
                      className={`w-full px-4 py-2.5 text-left hover:bg-slate-50 transition flex items-center gap-3 ${
                        isSelected ? 'bg-blue-50' : ''
                      }`}
                    >
                      <div
                        className={`flex-shrink-0 w-4 h-4 border-2 rounded ${
                          isSelected
                            ? 'bg-blue-600 border-blue-600'
                            : 'border-slate-300'
                        } flex items-center justify-center`}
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
                        <div className="text-sm font-medium text-slate-900 truncate">
                          {doc.title}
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

          {/* Footer with selection count */}
          {filteredDocuments.length > 0 && (
            <div className="p-3 border-t border-slate-200 bg-slate-50">
              <div className="flex justify-between items-center text-xs text-slate-600">
                <span>
                  {selectedDocumentIds.length === 0
                    ? 'No documents selected (searching all)'
                    : `${selectedDocumentIds.length} of ${documents.length} selected`}
                </span>
                {selectedDocumentIds.length > 0 && (
                  <button
                    onClick={clearAll}
                    className="text-blue-600 hover:text-blue-700 font-medium"
                  >
                    Clear all
                  </button>
                )}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
