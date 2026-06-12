/** Maps WizInvest routes to SaaSGate module_id (must match saassgate/apps/wizinvest.manifest.json). */

const PREFIX_RULES = [
  { prefix: '/wealth-builder', moduleId: 'wealth_builder' },
  { prefix: '/autopilot-buy', moduleId: 'autopilot_buy' },
  { prefix: '/autopilot', moduleId: 'autopilot_sell' },
  { prefix: '/ai-action-desk', moduleId: 'ai_advisor' },
  { prefix: '/trader-desk', moduleId: 'trader_desk' },
  { prefix: '/trader-view-advance', moduleId: 'trader_desk' },
  { prefix: '/reports', moduleId: 'reports' },
  { prefix: '/portfolio-advisor', moduleId: 'portfolio_advisor' },
  { prefix: '/analytics', moduleId: 'portfolio_advisor' },
  { prefix: '/profit-booking', moduleId: 'portfolio_advisor' },
  { prefix: '/saassgate', moduleId: null },
  { prefix: '/subscribe', moduleId: null },
  { prefix: '/dashboard', moduleId: 'dashboard' },
  { prefix: '/', moduleId: 'dashboard' },
]

export function moduleIdForPath(pathname) {
  const path = String(pathname || '/').split('?')[0]
  for (const { prefix, moduleId } of PREFIX_RULES) {
    if (prefix === '/' && path === '/') return moduleId
    if (prefix !== '/' && (path === prefix || path.startsWith(`${prefix}/`))) {
      return moduleId
    }
  }
  return null
}

export function isPathAllowedByEntitlements(pathname, allowedModules) {
  const mod = moduleIdForPath(pathname)
  if (mod == null) return true
  const set = allowedModules instanceof Set ? allowedModules : new Set(allowedModules || [])
  return set.has(mod)
}
