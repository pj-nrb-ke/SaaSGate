import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useSaasGateEntitlements } from '../../context/SaasGateEntitlementsContext'
import { setStoredTenantSlug } from '../../utils/saassgateEntitlements'

export default function SaasGateTenantEntryPage() {
  const { slug } = useParams()
  const navigate = useNavigate()
  const { refresh, setSlug, setHostAppCode } = useSaasGateEntitlements()
  const [message, setMessage] = useState('Activating your workspace…')

  useEffect(() => {
    const s = String(slug || '').trim().toLowerCase()
    if (!s) {
      setMessage('Invalid tenant link.')
      return
    }
    setStoredTenantSlug(s)
    setSlug(s)
    setHostAppCode('wizinvest')
    void (async () => {
      const data = await refresh(s, { appCode: 'wizinvest' })
      if (data?.success) {
        const app = String(data.app_code || 'wizinvest').toLowerCase()
        if (app === 'wizinvest') {
          navigate('/dashboard', { replace: true })
        } else {
          navigate(data.host_entry_path || `/h/${app}/${s}`, { replace: true })
        }
        return
      }
      setMessage('Could not activate this tenant. Check your link or subscribe again.')
    })()
  }, [slug, navigate, refresh, setSlug])

  return (
    <div className="mx-auto max-w-md rounded-lg border border-slate-200 bg-white p-6 text-center shadow-sm">
      <p className="text-sm text-slate-700">{message}</p>
    </div>
  )
}
