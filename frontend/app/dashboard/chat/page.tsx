export default function ChatPage() {
  return (
    <div className="flex flex-col h-full">
      <div className="border-b p-4">
        <h1 className="text-2xl font-bold">Chat</h1>
      </div>
      
      <div className="flex-1 p-8 overflow-y-auto">
        <div className="max-w-3xl mx-auto">
          <div className="text-center text-muted-foreground">
            <p>Start a conversation by asking a question about your documents</p>
          </div>
        </div>
      </div>
      
      <div className="border-t p-4">
        <div className="max-w-3xl mx-auto">
          <div className="flex gap-2">
            <input
              type="text"
              placeholder="Ask a question..."
              className="flex-1 px-4 py-2 border rounded-lg"
              disabled
            />
            <button 
              className="px-6 py-2 bg-primary text-primary-foreground rounded-lg hover:opacity-90"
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
