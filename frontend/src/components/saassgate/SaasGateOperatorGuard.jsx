import { useEffect, useState } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { fetchOperatorConfig, verifyOperatorSession } from '../../utils/saassgateApi'
import { clearOperatorToken, getOperatorToken } from '../../utils/saassgateOperatorAuth'

export default function SaasGateOperatorGuard({ children }) {
  const location = useLocation()
  const [phase, setPhase] = useState('checking')
  const [configError, setConfigError] = useState('')

  useEffect(() => {
    let cancelled = false

    async function check() {
      setPhase('checking')
      setConfigError('')
      try {
        const cfg = await fetchOperatorConfig()
        if (cancelled) return
        if (!cfg.auth_required) {
          setConfigError(
            'Operator login is disabled because SAASGATE_OPERATOR_TOKEN is not set on the backend. Add it to backend/.env and restart the API.',
          )
          setPhase('blocked')
          return
        }
        const token = getOperatorToken()
        if (!token) {
          setPhase('login')
          return
        }
        await verifyOperatorSession(token)
        if (cancelled) return
        setPhase('ok')
      } catch {
        if (cancelled) return
        clearOperatorToken()
        setPhase('login')
      }
    }

    void check()
    return () => {
      cancelled = true
    }
  }, [location.pathname])

  if (phase === 'checking') {
    return <p className="text-sm text-slate-600">Checking operator access…</p>
  }

  if (phase === 'blocked') {
    return (
      <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-4 text-sm text-amber-950">
        <p className="font-semibold">SaaSGate operator access not configured</p>
        <p className="mt-2 leading-relaxed">{configError}</p>
      </div>
    )
  }

  if (phase === 'login') {
    const returnTo = encodeURIComponent(location.pathname + location.search)
    return <Navigate to={`/saassgate/login?return=${returnTo}`} replace />
  }

  return children
}
