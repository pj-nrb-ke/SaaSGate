import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import {
  allowedModuleSet,
  getStoredTenantSlug,
  loadEntitlementsForSlug,
} from '../utils/saassgateEntitlements'

const SaasGateEntitlementsContext = createContext(null)

export function SaasGateEntitlementsProvider({ children }) {
  const [slug, setSlugState] = useState(() => getStoredTenantSlug())
  const [hostAppCode, setHostAppCodeState] = useState('wizinvest')
  const [entitlements, setEntitlements] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const refresh = useCallback(async (nextSlug, opts = {}) => {
    const s = String(nextSlug ?? slug ?? '').trim().toLowerCase()
    const ac = String(opts.appCode ?? hostAppCode ?? 'wizinvest').trim().toLowerCase()
    if (!s) {
      setEntitlements(null)
      setError('')
      return null
    }
    setLoading(true)
    setError('')
    try {
      const data = await loadEntitlementsForSlug(s, { force: true, appCode: ac })
      setEntitlements(data)
      return data
    } catch (e) {
      setEntitlements(null)
      setError(String(e?.message || 'Could not load plan entitlements.'))
      return null
    } finally {
      setLoading(false)
    }
  }, [slug, hostAppCode])

  useEffect(() => {
    if (!slug) {
      setEntitlements(null)
      return
    }
    void refresh(slug, { appCode: hostAppCode })
  }, [slug, hostAppCode, refresh])

  const allowedModules = useMemo(() => allowedModuleSet(entitlements), [entitlements])

  const value = useMemo(
    () => ({
      slug,
      setSlug: setSlugState,
      hostAppCode,
      setHostAppCode: setHostAppCodeState,
      entitlements,
      allowedModules,
      loading,
      error,
      refresh,
      isTenantMode: Boolean(slug),
    }),
    [slug, hostAppCode, entitlements, allowedModules, loading, error, refresh],
  )

  return (
    <SaasGateEntitlementsContext.Provider value={value}>
      {children}
    </SaasGateEntitlementsContext.Provider>
  )
}

export function useSaasGateEntitlements() {
  const ctx = useContext(SaasGateEntitlementsContext)
  if (!ctx) {
    throw new Error('useSaasGateEntitlements must be used within SaasGateEntitlementsProvider')
  }
  return ctx
}
