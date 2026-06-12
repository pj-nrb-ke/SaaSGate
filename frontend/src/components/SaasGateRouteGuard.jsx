import { Link, useLocation } from 'react-router-dom'
import { useSaasGateEntitlements } from '../context/SaasGateEntitlementsContext'
import { isPathAllowedByEntitlements } from '../utils/saassgateRouteMap'
import { clearStoredTenantSlug } from '../utils/saassgateEntitlements'

export default function SaasGateRouteGuard({ children }) {
  const location = useLocation()
  const { isTenantMode, allowedModules, loading, error, entitlements } = useSaasGateEntitlements()

  if (!isTenantMode) {
    return children
  }

  if (loading && !entitlements) {
    return (
      <p className="rounded-lg border border-slate-200 bg-white px-4 py-6 text-sm text-slate-600">
        Loading your plan…
      </p>
    )
  }

  if (error) {
    return (
      <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-4 text-sm text-rose-900">
        <p className="font-semibold">Plan could not be verified</p>
        <p className="mt-1">{error}</p>
        <p className="mt-2 text-xs text-rose-800/90">
          If the API is unreachable, start the backend (Docker or uvicorn) and ensure Vite proxies to port 8014 or 8000.
        </p>
        <div className="mt-3 flex flex-wrap gap-3">
          <button
            type="button"
            className="font-semibold underline"
            onClick={() => {
              clearStoredTenantSlug()
              window.location.reload()
            }}
          >
            Continue without tenant (legacy mode)
          </button>
          <Link to="/subscribe" className="font-semibold underline">
            View plans
          </Link>
        </div>
      </div>
    )
  }

  if (!isPathAllowedByEntitlements(location.pathname, allowedModules)) {
    return (
      <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-4 text-sm text-amber-950">
        <p className="font-semibold">Not included in your plan</p>
        <p className="mt-1">
          <span className="font-medium">{entitlements?.plan_name || entitlements?.plan_code}</span> does
          not include this module. Contact your administrator to upgrade.
        </p>
        <Link to="/dashboard" className="mt-3 inline-block font-semibold underline">
          Back to dashboard
        </Link>
      </div>
    )
  }

  return children
}
