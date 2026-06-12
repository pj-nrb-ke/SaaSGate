import { fetchEntitlements } from './saassgateApi'
import { clearStoredTenantId, setStoredTenantId } from './tenantApiHeaders'

const SLUG_KEY = 'saassgate_tenant_slug'
const CACHE_KEY = 'saassgate_entitlements_cache'
const CACHE_TTL_MS = 10 * 60 * 1000

export function getStoredTenantSlug() {
  try {
    return String(sessionStorage.getItem(SLUG_KEY) || '').trim().toLowerCase() || null
  } catch {
    return null
  }
}

export function setStoredTenantSlug(slug) {
  const s = String(slug || '').trim().toLowerCase()
  if (!s) return
  try {
    sessionStorage.setItem(SLUG_KEY, s)
  } catch {
    /* ignore */
  }
}

export function clearStoredTenantSlug() {
  try {
    sessionStorage.removeItem(SLUG_KEY)
    sessionStorage.removeItem(CACHE_KEY)
    clearStoredTenantId()
  } catch {
    /* ignore */
  }
}

function readCache(slug, appCode) {
  try {
    const raw = sessionStorage.getItem(CACHE_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw)
    const ac = String(appCode || 'wizinvest').toLowerCase()
    if (parsed?.slug !== slug || String(parsed?.app_code || 'wizinvest').toLowerCase() !== ac) return null
    if (Date.now() - Number(parsed.at || 0) > CACHE_TTL_MS) return null
    return parsed.data
  } catch {
    return null
  }
}

function writeCache(slug, data, appCode) {
  try {
    sessionStorage.setItem(
      CACHE_KEY,
      JSON.stringify({
        slug,
        app_code: String(appCode || 'wizinvest').toLowerCase(),
        at: Date.now(),
        data,
      }),
    )
  } catch {
    /* ignore */
  }
}

export async function loadEntitlementsForSlug(slug, { force = false, appCode = 'wizinvest' } = {}) {
  const s = String(slug || '').trim().toLowerCase()
  const ac = String(appCode || 'wizinvest').trim().toLowerCase()
  if (!s) return null
  if (!force) {
    const cached = readCache(s, ac)
    if (cached) return cached
  }
  const data = await fetchEntitlements(s, ac)
  if (data?.tenant_id) {
    setStoredTenantId(data.tenant_id)
  }
  writeCache(s, data, ac)
  return data
}

export function allowedModuleSet(entitlements) {
  const mods = entitlements?.modules
  if (!Array.isArray(mods)) return new Set()
  return new Set(mods.map((m) => String(m).toLowerCase()))
}
