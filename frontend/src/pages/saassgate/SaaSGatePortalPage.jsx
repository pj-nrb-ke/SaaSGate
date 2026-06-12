import { useCallback, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  bootstrapSaasGate,
  getModuleTree,
  listPlans,
  listProvisions,
  listSaasGateApps,
  operatorProvisionCustomer,
  upsertPlan,
} from '../../utils/saassgateApi'
import { clearOperatorToken } from '../../utils/saassgateOperatorAuth'

function formatInr(n) {
  const x = Number(n)
  if (!Number.isFinite(x)) return '—'
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(x)
}

export default function SaaSGatePortalPage() {
  const navigate = useNavigate()
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [apps, setApps] = useState([])
  const [appCode, setAppCode] = useState('wizinvest')
  const [moduleTree, setModuleTree] = useState([])
  const [plans, setPlans] = useState([])
  const [provisions, setProvisions] = useState([])
  const [signupResult, setSignupResult] = useState(null)
  const [signupForm, setSignupForm] = useState({
    plan_code: 'business',
    company_name: '',
    admin_email: '',
    admin_username: 'admin',
  })

  const refresh = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      await bootstrapSaasGate()
      const appRes = await listSaasGateApps()
      setApps(appRes.items || [])
      const code = appCode || 'wizinvest'
      const treeRes = await getModuleTree(code)
      setModuleTree(treeRes.module_tree || [])
      const planRes = await listPlans(code)
      setPlans(planRes.items || [])
      const provRes = await listProvisions()
      setProvisions(provRes.items || [])
    } catch (e) {
      setError(String(e?.message || 'Could not load SaaSGate.'))
    } finally {
      setLoading(false)
    }
  }, [appCode])


  async function handleSavePlanModules(plan) {
    const selected = window.prompt(
      `Module IDs for ${plan.plan_code} (comma-separated)`,
      (plan.module_ids || []).join(','),
    )
    if (selected == null) return
    const module_ids = selected
      .split(',')
      .map((s) => s.trim().toLowerCase())
      .filter(Boolean)
    try {
      await upsertPlan(appCode, plan.plan_code, {
        display_name: plan.display_name,
        price_inr: plan.price_inr,
        billing_cycle: plan.billing_cycle,
        max_seats: plan.max_seats,
        module_ids,
        is_public: true,
        sort_order: plan.sort_order,
      })
      await refresh()
    } catch (e) {
      setError(String(e?.message || 'Could not update plan.'))
    }
  }

  async function handleSignup(e) {
    e.preventDefault()
    setSignupResult(null)
    setError('')
    try {
      const res = await operatorProvisionCustomer({
        app_code: appCode,
        plan_code: signupForm.plan_code,
        company_name: signupForm.company_name,
        admin_email: signupForm.admin_email,
        admin_username: signupForm.admin_username,
      })
      setSignupResult(res)
      await refresh()
    } catch (err) {
      setError(String(err?.message || 'Signup failed.'))
    }
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">SaaSGate Portal</h1>
          <p className="mt-1 text-sm text-slate-600">
            Control plane for multi-tenant SaaS: apps, module trees, plans, licenses, and operator provisioning.
            Click <span className="font-semibold">Refresh</span> to load data after sign-in.
          </p>
        </div>
        <button
          type="button"
          className="rounded-md border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          onClick={() => {
            clearOperatorToken()
            navigate('/saassgate/login')
          }}
        >
          Sign out
        </button>
      </div>

      {!loading && apps.length === 0 && !error ? (
        <p className="rounded-lg border border-dashed border-slate-300 bg-slate-50 px-4 py-3 text-sm text-slate-600">
          Click <span className="font-semibold">Refresh</span> to bootstrap apps and load the portal.
        </p>
      ) : null}

      {error ? <p className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800">{error}</p> : null}

      <div className="flex flex-wrap items-center gap-2">
        <label className="text-xs font-semibold text-slate-600">
          App
          <select
            className="ml-2 rounded border border-slate-300 px-2 py-1 text-sm"
            value={appCode}
            onChange={(e) => setAppCode(e.target.value)}
          >
            {(apps.length ? apps : [{ app_code: 'wizinvest' }]).map((a) => (
              <option key={a.app_code} value={a.app_code}>
                {a.display_name || a.app_code}
              </option>
            ))}
          </select>
        </label>
        <button
          type="button"
          onClick={() => void refresh()}
          disabled={loading}
          className="rounded-md bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white disabled:opacity-50"
        >
          {loading ? 'Loading…' : 'Refresh'}
        </button>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Module tree</h2>
          <p className="mt-1 text-xs text-slate-600">From manifest (Git/repo discovery UI in a later phase).</p>
          <ul className="mt-3 max-h-64 space-y-1 overflow-y-auto text-xs text-slate-800">
            {moduleTree.map((m) => (
              <li key={m.module_id} className="rounded border border-slate-100 bg-slate-50 px-2 py-1">
                <span className="font-semibold">{m.module_id}</span> — {m.label}
                {m.routes?.length ? (
                  <span className="mt-0.5 block text-[10px] text-slate-500">{m.routes.join(', ')}</span>
                ) : null}
              </li>
            ))}
          </ul>
        </section>

        <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Plans</h2>
          <ul className="mt-3 space-y-2">
            {plans.map((p) => (
              <li key={p.plan_code} className="rounded border border-slate-100 bg-slate-50 px-3 py-2 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold text-slate-900">
                    {p.display_name} ({p.plan_code})
                  </span>
                  <span className="tabular-nums">{formatInr(p.price_inr)}/mo</span>
                </div>
                <p className="mt-1 text-slate-600">Modules: {(p.module_ids || []).join(', ') || '—'}</p>
                <button
                  type="button"
                  className="mt-2 text-[11px] font-semibold text-indigo-700 underline"
                  onClick={() => void handleSavePlanModules(p)}
                >
                  Edit modules
                </button>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <section className="rounded-lg border border-indigo-200 bg-indigo-50/40 p-4">
        <h2 className="text-sm font-semibold text-indigo-900">Customer signup (BUY NOW stub)</h2>
        <p className="mt-1 text-xs text-indigo-950/80">
          Creates tenant + license (shared DB profile). Welcome email when Brevo is configured — copy login URL from the result.
        </p>
        <form className="mt-3 grid gap-2 sm:grid-cols-2" onSubmit={handleSignup}>
          <label className="text-xs">
            Plan
            <select
              className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-sm"
              value={signupForm.plan_code}
              onChange={(e) => setSignupForm((f) => ({ ...f, plan_code: e.target.value }))}
            >
              {plans.map((p) => (
                <option key={p.plan_code} value={p.plan_code}>
                  {p.display_name}
                </option>
              ))}
            </select>
          </label>
          <label className="text-xs">
            Company name
            <input
              required
              className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-sm"
              value={signupForm.company_name}
              onChange={(e) => setSignupForm((f) => ({ ...f, company_name: e.target.value }))}
            />
          </label>
          <label className="text-xs">
            Admin email
            <input
              required
              type="email"
              className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-sm"
              value={signupForm.admin_email}
              onChange={(e) => setSignupForm((f) => ({ ...f, admin_email: e.target.value }))}
            />
          </label>
          <label className="text-xs">
            Admin username
            <input
              required
              className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-sm"
              value={signupForm.admin_username}
              onChange={(e) => setSignupForm((f) => ({ ...f, admin_username: e.target.value }))}
            />
          </label>
          <div className="sm:col-span-2">
            <button
              type="submit"
              className="rounded-md bg-indigo-700 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-800"
            >
              Provision customer
            </button>
          </div>
        </form>
        {signupResult ? (
          <div className="mt-3 rounded border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-950">
            <p>
              <strong>Slug:</strong> {signupResult.slug} · <strong>Login:</strong> {signupResult.login_url}
            </p>
            <p className="mt-1">
              <strong>License:</strong> {signupResult.license_key}
            </p>
          </div>
        ) : null}
      </section>

      <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Recent provisions</h2>
        <ul className="mt-2 space-y-1 text-xs text-slate-700">
          {provisions.length === 0 ? <li>No customers provisioned yet.</li> : null}
          {provisions.map((p) => (
            <li key={p.slug} className="rounded border border-slate-100 px-2 py-1">
              {p.company_name} · {p.app_code || '—'} · {p.slug} · {p.plan_code} · {p.login_url || '—'}
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}
