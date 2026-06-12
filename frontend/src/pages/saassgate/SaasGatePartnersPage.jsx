import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { bootstrapSaasGate, listPublicAppCatalog } from '../../utils/saassgateApi'

export default function SaasGatePartnersPage() {
  const [apps, setApps] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    void (async () => {
      setLoading(true)
      setError('')
      try {
        await bootstrapSaasGate()
        const res = await listPublicAppCatalog()
        setApps(res.items || [])
      } catch (e) {
        setError(String(e?.message || 'Could not load partner apps.'))
      } finally {
        setLoading(false)
      }
    })()
  }, [])

  return (
    <div className="mx-auto max-w-3xl space-y-6 p-4">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">SaaSGate partner apps</h1>
        <p className="mt-1 text-sm text-slate-600">
          Each product is a separate host app with its own manifest, plans, and entitlements. Subscribe per app.
        </p>
      </div>

      {error ? <p className="text-sm text-rose-700">{error}</p> : null}
      {loading ? <p className="text-sm text-slate-600">Loading…</p> : null}

      <ul className="space-y-3">
        {apps.map((a) => (
          <li
            key={a.app_code}
            className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-white px-4 py-3 shadow-sm"
          >
            <div>
              <p className="font-semibold text-slate-900">{a.display_name || a.app_code}</p>
              <p className="text-xs text-slate-500">
                {a.app_code} · {a.module_count} modules
              </p>
            </div>
            <Link
              to={a.subscribe_path || `/subscribe?app=${a.app_code}`}
              className="rounded-md bg-indigo-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-800"
            >
              Subscribe
            </Link>
          </li>
        ))}
      </ul>

      <p className="text-xs text-slate-500">
        Operators: manage apps at{' '}
        <Link to="/saassgate" className="font-semibold text-indigo-700 underline">
          SaaSGate portal
        </Link>
        .
      </p>
    </div>
  )
}
