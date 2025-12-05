export default function ChatPage() {
  return (
    <div className="flex flex-col h-[calc(100vh-140px)]">
      <div className="mb-4">
        <h1 className="text-3xl font-bold">Chat</h1>
        <p className="text-muted-foreground mt-1">Ask questions about your documents</p>
      </div>
      
      <div className="flex-1 border rounded-lg p-8 overflow-y-auto bg-card">
        <div className="max-w-3xl mx-auto">
          <div className="text-center text-muted-foreground">
            <p>Start a conversation by asking a question about your documents</p>
            <p className="text-sm mt-2">Upload some documents first to enable chat</p>
          </div>
        </div>
      </div>
      
      <div className="mt-4">
        <div className="max-w-3xl mx-auto">
          <div className="flex gap-2">
            <input
              type="text"
              placeholder="Ask a question..."
              className="flex-1 px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
              disabled
            />
            <button 
              className="px-6 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90 disabled:opacity-50"
              disabled
            >
              Send
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
