import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { completeCheckout } from '../../utils/saassgateApi'

export default function SaasGateSubscribeSuccessPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)

  useEffect(() => {
    const sessionId = searchParams.get('session_id')
    const localId = searchParams.get('local_id')
    if (!sessionId && !localId) {
      setError('Missing checkout session. Return to subscribe and try again.')
      return
    }
    void (async () => {
      try {
        const res = await completeCheckout({
          session_id: sessionId || undefined,
          local_id: localId || undefined,
        })
        setResult(res)
        if (res.slug) {
          setTimeout(() => navigate(`/t/${res.slug}`, { replace: true }), 2000)
        }
      } catch (e) {
        setError(String(e?.message || 'Could not complete provisioning.'))
      }
    })()
  }, [searchParams, navigate])

  const emailPreview = result?.welcome_email

  return (
    <div className="mx-auto max-w-lg space-y-4 rounded-lg border border-slate-200 bg-white p-6">
      <h1 className="text-xl font-bold text-slate-900">Payment received</h1>
      {error ? <p className="text-sm text-rose-700">{error}</p> : null}
      {!error && !result ? (
        <p className="text-sm text-slate-600">Provisioning your workspace…</p>
      ) : null}
      {result ? (
        <div className="space-y-2 text-sm text-emerald-950">
          <p className="font-semibold">Workspace ready</p>
          <p>Redirecting to {result.slug}…</p>
          <p className="text-xs text-slate-600">Login: {result.login_url}</p>
          {emailPreview?.preview_body ? (
            <pre className="mt-3 max-h-40 overflow-auto rounded border border-slate-200 bg-slate-50 p-2 text-[11px] text-slate-700">
              {emailPreview.preview_subject}
              {'\n\n'}
              {emailPreview.preview_body}
            </pre>
          ) : null}
        </div>
      ) : null}
      <p className="text-center text-xs">
        <Link to="/subscribe" className="underline">
          Back to plans
        </Link>
      </p>
    </div>
  )
}
