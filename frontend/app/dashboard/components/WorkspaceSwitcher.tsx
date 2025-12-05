'use client'

import { useState, useEffect } from 'react'
import { useAppStore } from '@/lib/store'
import { apiClient } from '@/lib/api-client'
import { ChevronDown, Check } from 'lucide-react'
import type { TenantWithRole } from '@/lib/types'

export function WorkspaceSwitcher() {
  const { currentTenant, tenants, switchTenant, setTenants } = useAppStore()
  const [isOpen, setIsOpen] = useState(false)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    // Load tenants if not already loaded
    if (tenants.length === 0) {
      loadTenants()
    }
  }, [])

  const loadTenants = async () => {
    try {
      const data = await apiClient.getTenants()
      setTenants(data)
    } catch (error) {
      console.error('Failed to load tenants:', error)
    }
  }

  const handleSwitch = async (tenant: TenantWithRole) => {
    if (tenant.id === currentTenant?.id) {
      setIsOpen(false)
      return
    }

    setLoading(true)
    try {
      await apiClient.switchTenant(tenant.id)
      switchTenant(tenant)
      setIsOpen(false)
      // Reload page to refresh data for new tenant
      window.location.reload()
    } catch (error) {
      console.error('Failed to switch tenant:', error)
    } finally {
      setLoading(false)
    }
  }

  if (!currentTenant) return null

  return (
    <div className="relative">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 w-full px-3 py-2 rounded-lg hover:bg-secondary transition-colors"
        disabled={loading}
      >
        <div className="flex-1 text-left">
          <div className="text-sm font-medium">{currentTenant.name}</div>
          <div className="text-xs text-muted-foreground capitalize">
            {currentTenant.user_role?.toLowerCase()}
          </div>
        </div>
        <ChevronDown className="h-4 w-4 text-muted-foreground" />
      </button>

      {isOpen && (
        <>
          {/* Backdrop */}
          <div
            className="fixed inset-0 z-10"
            onClick={() => setIsOpen(false)}
          />
          
          {/* Dropdown */}
          <div className="absolute top-full left-0 right-0 mt-2 bg-popover border border-border rounded-lg shadow-lg z-20 max-h-64 overflow-auto">
            <div className="p-2">
              <div className="px-2 py-1 text-xs font-semibold text-muted-foreground uppercase">
                Your Workspaces
              </div>
              {tenants.map((tenant) => (
                <button
                  key={tenant.id}
                  onClick={() => handleSwitch(tenant)}
                  className="flex items-center gap-2 w-full px-3 py-2 rounded-lg hover:bg-secondary transition-colors text-left"
                >
                  <div className="flex-1">
                    <div className="text-sm font-medium">{tenant.name}</div>
                    <div className="text-xs text-muted-foreground capitalize">
                      {tenant.user_role?.toLowerCase()}
                    </div>
                  </div>
                  {tenant.id === currentTenant.id && (
                    <Check className="h-4 w-4 text-primary" />
                  )}
                </button>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  )
}
