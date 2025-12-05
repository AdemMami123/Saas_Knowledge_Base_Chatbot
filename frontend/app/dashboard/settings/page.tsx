'use client'

import { useAppStore } from '@/lib/store'

export default function SettingsPage() {
  const { currentTenant } = useAppStore()

  return (
    <div>
      <h1 className="text-3xl font-bold mb-8">Workspace Settings</h1>
      
      <div className="max-w-2xl space-y-8">
        <div>
          <h2 className="text-xl font-semibold mb-4">General</h2>
          <div className="border rounded-lg p-6 bg-card">
            <div className="mb-4">
              <label className="block text-sm font-medium mb-2">Workspace Name</label>
              <input 
                type="text" 
                className="w-full px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary" 
                placeholder="My Workspace"
                defaultValue={currentTenant?.name}
                disabled
              />
              <p className="text-xs text-muted-foreground mt-1">
                Workspace editing will be available soon
              </p>
            </div>
            <div>
              <label className="block text-sm font-medium mb-2">Workspace Slug</label>
              <input 
                type="text" 
                className="w-full px-4 py-2 border rounded-lg bg-muted" 
                value={currentTenant?.slug}
                disabled
              />
            </div>
          </div>
        </div>

        <div>
          <h2 className="text-xl font-semibold mb-4">Team Members</h2>
          <div className="border rounded-lg p-6 bg-card">
            <p className="text-muted-foreground">Team management will be available in a future sprint</p>
          </div>
        </div>

        <div>
          <h2 className="text-xl font-semibold mb-4">Danger Zone</h2>
          <div className="border border-destructive/50 rounded-lg p-6 bg-card">
            <button className="px-4 py-2 bg-destructive text-destructive-foreground rounded-lg hover:opacity-90 disabled:opacity-50" disabled>
              Delete Workspace
            </button>
            <p className="text-xs text-muted-foreground mt-2">
              This action will be available soon
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
