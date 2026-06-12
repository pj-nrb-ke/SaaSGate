import { apiUrl } from './apiRoot'
import { getOperatorApiHeaders } from './saassgateOperatorAuth'
import { getTenantApiHeaders } from './tenantApiHeaders'

async function sgFetch(path, options = {}, { operator = false } = {}) {
  const baseHeaders = {
    Accept: 'application/json',
    ...(options.body ? { 'Content-Type': 'application/json' } : {}),
    ...(options.headers || {}),
  }
  const headers = operator
    ? getOperatorApiHeaders(baseHeaders)
    : getTenantApiHeaders(baseHeaders)

  const res = await fetch(apiUrl(path), {
    ...options,
    headers,
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const detail = typeof data?.detail === 'string' ? data.detail : 'Request failed.'
    throw new Error(detail)
  }
  return data
}

export function fetchOperatorConfig() {
  return sgFetch('/api/saassgate/operator/config')
}

export function verifyOperatorSession(token) {
  return sgFetch('/api/saassgate/operator/session', {
    method: 'POST',
    body: JSON.stringify({ token: String(token || '').trim() }),
  })
}

export function bootstrapSaasGate() {
  return sgFetch('/api/saassgate/bootstrap', { method: 'POST' }, { operator: true })
}

export function listSaasGateApps() {
  return sgFetch('/api/saassgate/apps', {}, { operator: true })
}

export function getModuleTree(appCode) {
  return sgFetch(`/api/saassgate/apps/${encodeURIComponent(appCode)}/module-tree`, {}, { operator: true })
}

export function listPlans(appCode, { publicOnly = true } = {}) {
  const qs = publicOnly ? '' : '?public_only=false'
  return sgFetch(
    `/api/saassgate/apps/${encodeURIComponent(appCode)}/plans${qs}`,
    {},
    { operator: !publicOnly },
  )
}

export function upsertPlan(appCode, planCode, body) {
  return sgFetch(
    `/api/saassgate/apps/${encodeURIComponent(appCode)}/plans/${encodeURIComponent(planCode)}`,
    { method: 'PUT', body: JSON.stringify(body) },
    { operator: true },
  )
}

/** Public subscribe BUY NOW */
export function signupCustomer(body) {
  return sgFetch('/api/saassgate/signup', { method: 'POST', body: JSON.stringify(body) })
}

/** Operator portal: provision test customer */
export function operatorProvisionCustomer(body) {
  return sgFetch(
    '/api/saassgate/operator/provision',
    { method: 'POST', body: JSON.stringify(body) },
    { operator: true },
  )
}

export function listProvisions() {
  return sgFetch('/api/saassgate/provisions?limit=30', {}, { operator: true })
}

export function registerAppFromBuiltin(appCode, gitRepoUrl) {
  return sgFetch(
    '/api/saassgate/apps/register',
    {
      method: 'POST',
      body: JSON.stringify({ load_builtin: appCode, git_repo_url: gitRepoUrl || null }),
    },
    { operator: true },
  )
}

export function fetchEntitlements(slug, appCode) {
  const params = new URLSearchParams({ slug: String(slug || '').trim() })
  if (appCode) params.set('app_code', String(appCode).trim().toLowerCase())
  return sgFetch(`/api/saassgate/entitlements?${params.toString()}`)
}

export function listPublicAppCatalog() {
  return sgFetch('/api/saassgate/apps/public-catalog')
}

export function listPublicPlans(appCode = 'wizinvest') {
  return listPlans(appCode, { publicOnly: true })
}

export function fetchBillingStatus() {
  return sgFetch('/api/saassgate/billing/status')
}

export function createCheckoutSession(body) {
  return sgFetch('/api/saassgate/checkout/session', {
    method: 'POST',
    body: JSON.stringify(body),
  })
}

export function completeCheckout({ session_id, local_id }) {
  const params = new URLSearchParams()
  if (session_id) params.set('session_id', session_id)
  if (local_id) params.set('local_id', local_id)
  const q = params.toString()
  return sgFetch(`/api/saassgate/checkout/complete${q ? `?${q}` : ''}`, { method: 'POST' })
}
