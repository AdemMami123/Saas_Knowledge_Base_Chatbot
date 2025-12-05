export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <div className="flex h-screen">
      {/* Sidebar - will be implemented in Sprint 1 */}
      <aside className="w-64 border-r bg-muted/40 p-4">
        <div className="mb-8">
          <h2 className="text-xl font-bold">SaaS Chatbot</h2>
        </div>
        <nav className="space-y-2">
          <a href="/dashboard" className="block px-4 py-2 rounded hover:bg-secondary">
            Dashboard
          </a>
          <a href="/dashboard/documents" className="block px-4 py-2 rounded hover:bg-secondary">
            Documents
          </a>
          <a href="/dashboard/chat" className="block px-4 py-2 rounded hover:bg-secondary">
            Chat
          </a>
          <a href="/dashboard/settings" className="block px-4 py-2 rounded hover:bg-secondary">
            Settings
          </a>
          <a href="/dashboard/billing" className="block px-4 py-2 rounded hover:bg-secondary">
            Billing
          </a>
        </nav>
      </aside>
      
      {/* Main content */}
      <main className="flex-1 overflow-y-auto">
        {children}
      </main>
    </div>
  )
}
