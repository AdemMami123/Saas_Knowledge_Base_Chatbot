'use client'

import { useAppStore } from '@/lib/store'
import { useRouter } from 'next/navigation'
import { WorkspaceSwitcher } from './WorkspaceSwitcher'
import { LogOut, User, Settings } from 'lucide-react'
import { useState } from 'react'
import { apiClient } from '@/lib/api-client'

export function DashboardHeader() {
  const { user, logout } = useAppStore()
  const router = useRouter()
  const [showUserMenu, setShowUserMenu] = useState(false)

  const handleLogout = async () => {
    try {
      await apiClient.logout()
      logout()
      router.push('/login')
    } catch (error) {
      console.error('Logout failed:', error)
    }
  }

  return (
    <header className="border-b border-border bg-background">
      <div className="flex items-center justify-between px-6 py-4">
        <div className="flex items-center gap-4">
          <h1 className="text-xl font-bold">SaaS Chatbot</h1>
        </div>

        <div className="flex items-center gap-4">
          {/* Workspace Switcher */}
          <div className="w-64">
            <WorkspaceSwitcher />
          </div>

          {/* User Menu */}
          <div className="relative">
            <button
              onClick={() => setShowUserMenu(!showUserMenu)}
              className="flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-secondary transition-colors"
            >
              <div className="h-8 w-8 rounded-full bg-primary text-primary-foreground flex items-center justify-center text-sm font-medium">
                {user?.full_name?.charAt(0).toUpperCase() || 'U'}
              </div>
              <div className="text-left hidden md:block">
                <div className="text-sm font-medium">{user?.full_name}</div>
                <div className="text-xs text-muted-foreground">{user?.email}</div>
              </div>
            </button>

            {showUserMenu && (
              <>
                {/* Backdrop */}
                <div
                  className="fixed inset-0 z-10"
                  onClick={() => setShowUserMenu(false)}
                />

                {/* Menu */}
                <div className="absolute right-0 mt-2 w-56 bg-popover border border-border rounded-lg shadow-lg z-20">
                  <div className="p-2">
                    <button
                      onClick={() => {
                        router.push('/dashboard/settings')
                        setShowUserMenu(false)
                      }}
                      className="flex items-center gap-2 w-full px-3 py-2 rounded-lg hover:bg-secondary transition-colors text-left"
                    >
                      <Settings className="h-4 w-4" />
                      <span className="text-sm">Settings</span>
                    </button>
                    <button
                      onClick={() => {
                        router.push('/dashboard/settings/profile')
                        setShowUserMenu(false)
                      }}
                      className="flex items-center gap-2 w-full px-3 py-2 rounded-lg hover:bg-secondary transition-colors text-left"
                    >
                      <User className="h-4 w-4" />
                      <span className="text-sm">Profile</span>
                    </button>
                    <div className="border-t border-border my-2" />
                    <button
                      onClick={handleLogout}
                      className="flex items-center gap-2 w-full px-3 py-2 rounded-lg hover:bg-destructive/10 text-destructive transition-colors text-left"
                    >
                      <LogOut className="h-4 w-4" />
                      <span className="text-sm">Log out</span>
                    </button>
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      </div>
    </header>
  )
}
