import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import PremiumPageHeader from '../../components/PremiumPageHeader'
import { fetchOperatorConfig, verifyOperatorSession } from '../../utils/saassgateApi'
import { getOperatorToken, setOperatorToken } from '../../utils/saassgateOperatorAuth'

export default function SaasGateOperatorLoginPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const returnPath = searchParams.get('return') || '/saassgate'

  const [tokenInput, setTokenInput] = useState('')
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [authRequired, setAuthRequired] = useState(true)

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const cfg = await fetchOperatorConfig()
        if (cancelled) return
        setAuthRequired(Boolean(cfg.auth_required))
        const existing = getOperatorToken()
        if (existing && cfg.auth_required) {
          try {
            await verifyOperatorSession(existing)
            if (!cancelled) navigate(returnPath, { replace: true })
          } catch {
            // stay on login
          }
        }
      } catch (e) {
        if (!cancelled) setError(String(e?.message || 'Could not reach SaaSGate API.'))
      } finally {
        if (!cancelled) setLoading(false)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [navigate, returnPath])

  async function handleSubmit(e) {
    e.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      await verifyOperatorSession(tokenInput)
      setOperatorToken(tokenInput)
      navigate(returnPath, { replace: true })
    } catch (err) {
      setError(String(err?.message || 'Invalid operator token.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="mx-auto max-w-lg space-y-6 pb-12">
      <PremiumPageHeader
        kicker="WizInvest · SaaSGate"
        title="Operator sign-in"
        description={
          <p>
            The control plane portal is restricted. Enter the operator token from{' '}
            <span className="font-semibold text-white">SAASGATE_OPERATOR_TOKEN</span> in backend
            environment (not shared with customer subscribe flows).
          </p>
        }
      />

      {loading ? (
        <p className="text-sm text-slate-600">Loading…</p>
      ) : !authRequired ? (
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-4 text-sm text-amber-950">
          <p className="font-semibold">Operator token not configured</p>
          <p className="mt-2">
            Set <code className="text-xs">SAASGATE_OPERATOR_TOKEN</code> in <code className="text-xs">backend/.env</code>{' '}
            and restart the backend, then reload this page.
          </p>
        </div>
      ) : (
        <form
          onSubmit={(e) => void handleSubmit(e)}
          className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          <label className="block text-sm font-semibold text-slate-800" htmlFor="operator-token">
            Operator token
          </label>
          <input
            id="operator-token"
            type="password"
            autoComplete="off"
            value={tokenInput}
            onChange={(e) => setTokenInput(e.target.value)}
            className="mt-2 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            placeholder="Paste SAASGATE_OPERATOR_TOKEN"
            required
            minLength={8}
          />
          {error ? <p className="mt-3 text-sm text-rose-700">{error}</p> : null}
          <button
            type="submit"
            disabled={submitting}
            className="mt-4 w-full rounded-md bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
          >
            {submitting ? 'Verifying…' : 'Sign in to portal'}
          </button>
          <p className="mt-4 text-center text-xs text-slate-500">
            <Link to="/subscribe" className="font-semibold text-sky-700 underline">
              Customer subscribe
            </Link>
            {' · '}
            <Link to="/dashboard" className="font-semibold text-slate-600 underline">
              Dashboard
            </Link>
          </p>
        </form>
      )}
    </section>
  )
}
