export default function SettingsPage() {
  return (
    <div className="p-8">
      <h1 className="text-3xl font-bold mb-8">Workspace Settings</h1>
      
      <div className="max-w-2xl space-y-8">
        <div>
          <h2 className="text-xl font-semibold mb-4">General</h2>
          <div className="border rounded-lg p-6">
            <div className="mb-4">
              <label className="block text-sm font-medium mb-2">Workspace Name</label>
              <input 
                type="text" 
                className="w-full px-4 py-2 border rounded-lg" 
                placeholder="My Workspace"
              />
            </div>
          </div>
        </div>

        <div>
          <h2 className="text-xl font-semibold mb-4">Team Members</h2>
          <div className="border rounded-lg p-6">
            <p className="text-muted-foreground">Team management will be available in Sprint 4</p>
          </div>
        </div>
      </div>
    </div>
  )
}
