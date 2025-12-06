import { useEffect, useState } from 'react'
import { useAppStore } from './store'

/**
 * Hook to ensure Zustand store is hydrated from localStorage
 * Returns true when the store is ready to use
 */
export function useStoreHydrated() {
  const [hydrated, setHydrated] = useState(false)

  useEffect(() => {
    // First render is always server-side in Next.js, so we need to wait for client hydration
    setHydrated(true)
  }, [])

  return hydrated
}

/**
 * Hook to safely access authenticated user and tenant
 * Returns null while store is hydrating
 */
export function useAuth() {
  const hydrated = useStoreHydrated()
  const { user, currentTenant, isAuthenticated } = useAppStore()

  // During hydration, return loading state
  if (!hydrated) {
    return {
      user: null,
      currentTenant: null,
      isAuthenticated: false,
      isLoading: true,
    }
  }

  return {
    user,
    currentTenant,
    isAuthenticated,
    isLoading: false,
  }
}
