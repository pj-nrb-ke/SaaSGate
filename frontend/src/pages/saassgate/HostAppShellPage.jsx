import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useSaasGateEntitlements } from '../../context/SaasGateEntitlementsContext'
import { fetchEntitlements } from '../../utils/saassgateApi'
import { setStoredTenantSlug } from '../../utils/saassgateEntitlements'

const MODULE_BLURBS = {
  dashboard: 'Workspace overview and quick links for your team.',
  learning_vault: 'Store playbooks, charts, and research notes in one vault.',
  research_hub: 'Curated watchlists and thematic research lanes.',
  knowledge_exports: 'Export vault content to PDF and shared folders.',
}

export default function HostAppShellPage() {
  const { appCode, slug } = useParams()
  const { setSlug } = useSaasGateEntitlements()
  const [ent, setEnt] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  const code = String(appCode || '').trim().toLowerCase()
  const tenantSlug = String(slug || '').trim().toLowerCase()

  useEffect(() => {
    if (!tenantSlug) {
      setError('Invalid tenant link.')
      setLoading(false)
      return
    }
    setStoredTenantSlug(tenantSlug)
    setSlug(tenantSlug)
    void (async () => {
      setLoading(true)
      setError('')
      try {
        const data = await fetchEntitlements(tenantSlug, code)
        if (!data?.success) {
          setError('Could not load entitlements.')
          return
        }
        if (data.app_code && data.app_code !== code) {
          setError('This workspace belongs to a different product.')
          return
        }
        setEnt(data)
      } catch (e) {
        setError(String(e?.message || 'Could not activate workspace.'))
      } finally {
        setLoading(false)
      }
    })()
  }, [tenantSlug, code, setSlug])

  const enabled = useMemo(
    () => new Set((ent?.modules || []).map((m) => String(m).toLowerCase())),
    [ent],
  )

  const modules = ent?.module_details || []

  const appTitle =
    code === 'wizvault'
      ? 'WizVault'
      : ent?.app_code
        ? String(ent.app_code)
        : code

  return (
    <div className="mx-auto max-w-3xl space-y-6 p-4">
      <div>
        <p className="text-xs font-semibold uppercase tracking-wide text-indigo-700">SaaSGate host app</p>
        <h1 className="text-2xl font-bold text-slate-900">{appTitle}</h1>
        <p className="mt-1 text-sm text-slate-600">
          Tenant <span className="font-mono text-slate-800">{tenantSlug || '—'}</span>
          {ent?.plan_name ? (
            <>
              {' '}
              · Plan <span className="font-semibold">{ent.plan_name}</span>
            </>
          ) : null}
        </p>
      </div>

      {loading ? <p className="text-sm text-slate-600">Loading workspace…</p> : null}
      {error ? <p className="text-sm text-rose-700">{error}</p> : null}

      {!loading && !error && ent ? (
        <>
          <p className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-900">
            Workspace active. Modules below match your subscription; disabled items require a plan upgrade.
          </p>
          <ul className="grid gap-3 sm:grid-cols-2">
            {modules.map((m) => {
              const on = enabled.has(String(m.module_id).toLowerCase())
              return (
                <li
                  key={m.module_id}
                  className={`rounded-lg border px-4 py-3 ${
                    on
                      ? 'border-indigo-200 bg-white shadow-sm'
                      : 'border-slate-200 bg-slate-50 opacity-70'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className="text-sm font-semibold text-slate-900">{m.label || m.module_id}</span>
                    <span
                      className={`shrink-0 rounded px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                        on ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-600'
                      }`}
                    >
                      {on ? 'Included' : 'Upgrade'}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-600">
                    {MODULE_BLURBS[m.module_id] || 'Module entitlement from SaaSGate manifest.'}
                  </p>
                  <p className="mt-2 font-mono text-[10px] text-slate-500">{m.module_id}</p>
                </li>
              )
            })}
          </ul>
          <div className="flex flex-wrap gap-3 text-sm">
            <Link to="/partners" className="font-semibold text-indigo-700 underline">
              All partner apps
            </Link>
            <Link to={`/subscribe?app=${code}`} className="text-slate-600 underline">
              Change plan
            </Link>
            {code === 'wizvault' && tenantSlug ? (
              <Link to={`/h/wizvault/${tenantSlug}/vault/library`} className="text-slate-600 underline">
                Open WizVault library
              </Link>
            ) : null}
          </div>
        </>
      ) : null}
    </div>
  )
}
