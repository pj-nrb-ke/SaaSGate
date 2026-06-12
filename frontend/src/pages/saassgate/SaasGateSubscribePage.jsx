import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import {
  bootstrapSaasGate,
  createCheckoutSession,
  fetchBillingStatus,
  listPublicAppCatalog,
  listPublicPlans,
  signupCustomer,
} from '../../utils/saassgateApi'

function formatInr(n) {
  const x = Number(n)
  if (!Number.isFinite(x)) return '—'
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(x)
}

export default function SaasGateSubscribePage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const appCode = searchParams.get('app') || 'wizinvest'
  const cancelled = searchParams.get('cancelled')
  const [catalog, setCatalog] = useState([])
  const [plans, setPlans] = useState([])
  const [billing, setBilling] = useState({ stripe_configured: false, flow: 'direct_signup' })
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const [form, setForm] = useState({
    plan_code: 'business',
    company_name: '',
    admin_email: '',
    admin_username: 'admin',
  })

  useEffect(() => {
    void (async () => {
      setLoading(true)
      setError('')
      try {
        await bootstrapSaasGate()
        const [planRes, billRes, catRes] = await Promise.all([
          listPublicPlans(appCode),
          fetchBillingStatus(),
          listPublicAppCatalog(),
        ])
        setCatalog(catRes.items || [])
        setPlans(planRes.items || [])
        setBilling(billRes)
        if (planRes.items?.length && !planRes.items.some((p) => p.plan_code === form.plan_code)) {
          setForm((f) => ({ ...f, plan_code: planRes.items[0].plan_code }))
        }
      } catch (e) {
        setError(String(e?.message || 'Could not load plans.'))
      } finally {
        setLoading(false)
      }
    })()
  }, [appCode])

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setResult(null)
    setSubmitting(true)
    const payload = {
      app_code: appCode,
      plan_code: form.plan_code,
      company_name: form.company_name,
      admin_email: form.admin_email,
      admin_username: form.admin_username,
    }
    try {
      if (billing.stripe_configured) {
        const checkout = await createCheckoutSession(payload)
        if (checkout.mode === 'stripe' && checkout.checkout_url) {
          window.location.href = checkout.checkout_url
          return
        }
      }
      const res = await signupCustomer(payload)
      setResult(res)
      if (res.slug) {
        const ac = String(res.app_code || appCode).toLowerCase()
        const dest = ac === 'wizinvest' ? `/t/${res.slug}` : `/h/${ac}/${res.slug}`
        setTimeout(() => navigate(dest, { replace: true }), 2000)
      }
    } catch (err) {
      setError(String(err?.message || 'Checkout failed.'))
    } finally {
      setSubmitting(false)
    }
  }

  const selectedPlan = plans.find((p) => p.plan_code === form.plan_code)
  const appLabel =
    catalog.find((a) => a.app_code === appCode)?.display_name ||
    (appCode === 'wizvault' ? 'WizVault' : 'WizInvest')
  const payLabel = billing.stripe_configured
    ? 'Buy now — pay with Stripe'
    : 'Buy now — provision workspace (dev)'

  return (
    <div className="mx-auto max-w-2xl space-y-6 p-4">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Subscribe to {appLabel}</h1>
        <p className="mt-1 text-sm text-slate-600">
          Choose a plan, pay (Stripe when configured), then open your tenant workspace.
        </p>
        {catalog.length > 1 ? (
          <label className="mt-3 block text-xs font-semibold text-slate-600">
            Product
            <select
              className="mt-1 rounded border border-slate-300 px-2 py-1 text-sm"
              value={appCode}
              onChange={(e) => navigate(`/subscribe?app=${e.target.value}`, { replace: true })}
            >
              {catalog.map((a) => (
                <option key={a.app_code} value={a.app_code}>
                  {a.display_name || a.app_code}
                </option>
              ))}
            </select>
          </label>
        ) : null}
        {billing.stripe_configured ? (
          <p className="mt-2 text-xs font-medium text-indigo-800">Billing: Stripe Checkout</p>
        ) : (
          <p className="mt-2 text-xs font-medium text-amber-800">
            Billing: direct provision (set STRIPE_SECRET_KEY for live Stripe test)
          </p>
        )}
      </div>

      {cancelled ? (
        <p className="text-sm text-amber-800">Checkout cancelled. You can try again below.</p>
      ) : null}

      {error ? <p className="text-sm text-rose-700">{error}</p> : null}

      {loading ? <p className="text-sm text-slate-600">Loading plans…</p> : null}

      {!loading && plans.length > 0 ? (
        <div className="grid gap-3 sm:grid-cols-3">
          {plans.map((p) => (
            <button
              key={p.plan_code}
              type="button"
              onClick={() => setForm((f) => ({ ...f, plan_code: p.plan_code }))}
              className={`rounded-lg border px-3 py-3 text-left text-sm transition ${
                form.plan_code === p.plan_code
                  ? 'border-indigo-500 bg-indigo-50 ring-1 ring-indigo-300'
                  : 'border-slate-200 bg-white hover:border-slate-300'
              }`}
            >
              <p className="font-semibold text-slate-900">{p.display_name}</p>
              <p className="mt-1 tabular-nums text-indigo-800">{formatInr(p.price_inr)}/mo</p>
              <p className="mt-2 text-[11px] text-slate-600">
                {(p.module_ids || []).length} modules
              </p>
              {p.plan_code === 'corporate' ? (
                <p className="mt-1 text-[10px] text-slate-500">Isolated DB schema</p>
              ) : null}
            </button>
          ))}
        </div>
      ) : null}

      {selectedPlan ? (
        <p className="text-xs text-slate-600">
          Includes: <span className="font-medium">{(selectedPlan.module_ids || []).join(', ')}</span>
        </p>
      ) : null}

      <form onSubmit={handleSubmit} className="space-y-3 rounded-lg border border-slate-200 bg-white p-4">
        <label className="block text-xs font-semibold text-slate-700">
          Company name
          <input
            required
            className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={form.company_name}
            onChange={(e) => setForm((f) => ({ ...f, company_name: e.target.value }))}
          />
        </label>
        <label className="block text-xs font-semibold text-slate-700">
          Admin email
          <input
            required
            type="email"
            className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={form.admin_email}
            onChange={(e) => setForm((f) => ({ ...f, admin_email: e.target.value }))}
          />
        </label>
        <label className="block text-xs font-semibold text-slate-700">
          Admin username
          <input
            required
            className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={form.admin_username}
            onChange={(e) => setForm((f) => ({ ...f, admin_username: e.target.value }))}
          />
        </label>
        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded-md bg-indigo-700 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-800 disabled:opacity-60"
        >
          {submitting ? 'Please wait…' : payLabel}
        </button>
      </form>

      {result ? (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-950">
          <p className="font-semibold">Workspace ready</p>
          <p className="mt-1">Redirecting to your tenant…</p>
          <p className="mt-2 text-xs">Slug: {result.slug}</p>
          {result.welcome_email?.preview_body ? (
            <pre className="mt-2 max-h-32 overflow-auto rounded border border-emerald-100 bg-white p-2 text-[10px]">
              {result.welcome_email.preview_body}
            </pre>
          ) : null}
        </div>
      ) : null}

      <p className="text-center text-xs text-slate-500">
        <Link to="/dashboard" className="underline">
          Legacy mode (no tenant)
        </Link>
        {' · '}
        <Link to="/partners" className="underline">
          All apps
        </Link>
        {' · '}
        <Link to="/saassgate" className="underline">
          Operator portal
        </Link>
      </p>
    </div>
  )
}
