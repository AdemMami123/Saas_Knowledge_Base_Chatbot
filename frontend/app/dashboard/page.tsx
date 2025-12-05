export default function DashboardPage() {
  return (
    <div className="p-8">
      <h1 className="text-3xl font-bold mb-8">Dashboard</h1>
      
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="p-6 border rounded-lg">
          <h3 className="text-sm font-medium text-muted-foreground">Total Documents</h3>
          <p className="text-3xl font-bold mt-2">0</p>
        </div>
        
        <div className="p-6 border rounded-lg">
          <h3 className="text-sm font-medium text-muted-foreground">Chat Sessions</h3>
          <p className="text-3xl font-bold mt-2">0</p>
        </div>
        
        <div className="p-6 border rounded-lg">
          <h3 className="text-sm font-medium text-muted-foreground">Team Members</h3>
          <p className="text-3xl font-bold mt-2">1</p>
        </div>
      </div>

      <div className="mt-8">
        <h2 className="text-xl font-semibold mb-4">Recent Activity</h2>
        <div className="border rounded-lg p-6">
          <p className="text-muted-foreground">No activity yet. Upload a document to get started!</p>
        </div>
      </div>
    </div>
  )
}
