export default function HomePage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-24">
      <div className="max-w-5xl w-full">
        <h1 className="text-4xl font-bold text-center mb-8">
          Welcome to SaaS Chatbot
        </h1>
        <p className="text-xl text-center text-muted-foreground mb-12">
          Upload your documents and chat with them using AI-powered RAG
        </p>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8 mt-12">
          <div className="p-6 border rounded-lg">
            <h3 className="text-xl font-semibold mb-2">📄 Upload Documents</h3>
            <p className="text-muted-foreground">
              Support for PDF, DOCX, URLs, and more
            </p>
          </div>
          
          <div className="p-6 border rounded-lg">
            <h3 className="text-xl font-semibold mb-2">💬 Chat with AI</h3>
            <p className="text-muted-foreground">
              Ask questions and get answers from your documents
            </p>
          </div>
          
          <div className="p-6 border rounded-lg">
            <h3 className="text-xl font-semibold mb-2">👥 Team Collaboration</h3>
            <p className="text-muted-foreground">
              Share knowledge bases with your team
            </p>
          </div>
        </div>

        <div className="flex justify-center gap-4 mt-12">
          <a
            href="/sign-up"
            className="px-6 py-3 bg-primary text-primary-foreground rounded-lg font-semibold hover:opacity-90 transition-opacity"
          >
            Get Started
          </a>
          <a
            href="/sign-in"
            className="px-6 py-3 border border-border rounded-lg font-semibold hover:bg-secondary transition-colors"
          >
            Sign In
          </a>
        </div>
      </div>
    </main>
  )
}
