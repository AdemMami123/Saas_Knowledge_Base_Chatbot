import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { User, TenantWithRole } from './types'

interface AppState {
  user: User | null
  currentTenant: TenantWithRole | null
  tenants: TenantWithRole[]
  isAuthenticated: boolean
  
  // Actions
  setUser: (user: User | null) => void
  setCurrentTenant: (tenant: TenantWithRole | null) => void
  setTenants: (tenants: TenantWithRole[]) => void
  switchTenant: (tenant: TenantWithRole) => void
  logout: () => void
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      user: null,
      currentTenant: null,
      tenants: [],
      isAuthenticated: false,

      setUser: (user) =>
        set({ user, isAuthenticated: !!user }),

      setCurrentTenant: (tenant) => {
        set({ currentTenant: tenant })
        // Store tenant ID in localStorage for API client
        if (tenant) {
          localStorage.setItem('current_tenant_id', tenant.id)
        } else {
          localStorage.removeItem('current_tenant_id')
        }
      },

      setTenants: (tenants) =>
        set({ tenants }),

      switchTenant: (tenant) => {
        set({ currentTenant: tenant })
        localStorage.setItem('current_tenant_id', tenant.id)
      },

      logout: () => {
        set({
          user: null,
          currentTenant: null,
          tenants: [],
          isAuthenticated: false,
        })
        localStorage.removeItem('current_tenant_id')
      },
    }),
    {
      name: 'app-storage',
      partialize: (state) => ({
        user: state.user,
        currentTenant: state.currentTenant,
        tenants: state.tenants,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
)
