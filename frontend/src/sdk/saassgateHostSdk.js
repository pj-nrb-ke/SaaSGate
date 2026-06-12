/**
 * SaaSGate host SDK (WizInvest) — entitlements + tenant API headers.
 * @module saassgateHostSdk
 */
import { fetchEntitlements } from '../utils/saassgateApi'
import {
  clearStoredTenantSlug,
  getStoredTenantSlug,
  loadEntitlementsForSlug,
  setStoredTenantSlug,
} from '../utils/saassgateEntitlements'
import {
  clearStoredTenantId,
  getStoredTenantId,
  getTenantApiHeaders,
  setStoredTenantId,
} from '../utils/tenantApiHeaders'
import { isPathAllowedByEntitlements, moduleIdForPath } from '../utils/saassgateRouteMap'

export {
  clearStoredTenantSlug,
  clearStoredTenantId,
  fetchEntitlements,
  getStoredTenantSlug,
  getStoredTenantId,
  getTenantApiHeaders,
  isPathAllowedByEntitlements,
  loadEntitlementsForSlug,
  moduleIdForPath,
  setStoredTenantSlug,
  setStoredTenantId,
}

/** Activate tenant from SaaSGate slug (after subscribe or /t/:slug). */
export async function activateTenantSlug(slug) {
  const s = String(slug || '').trim().toLowerCase()
  if (!s) return null
  setStoredTenantSlug(s)
  const data = await loadEntitlementsForSlug(s, { force: true })
  if (data?.tenant_id) {
    setStoredTenantId(data.tenant_id)
  }
  return data
}

/** Whether SaaSGate tenant mode is active in this browser session. */
export function isTenantModeActive() {
  return Boolean(getStoredTenantSlug())
}
