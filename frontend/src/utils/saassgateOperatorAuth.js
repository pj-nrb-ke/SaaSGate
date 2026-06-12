const STORAGE_KEY = 'wiz.saassgate.operator_token'

export function getOperatorToken() {
  try {
    return String(sessionStorage.getItem(STORAGE_KEY) || '').trim()
  } catch {
    return ''
  }
}

export function setOperatorToken(token) {
  const t = String(token || '').trim()
  if (!t) {
    clearOperatorToken()
    return
  }
  sessionStorage.setItem(STORAGE_KEY, t)
}

export function clearOperatorToken() {
  try {
    sessionStorage.removeItem(STORAGE_KEY)
  } catch {
    // ignore
  }
}

export function getOperatorApiHeaders(extra = {}) {
  const token = getOperatorToken()
  const headers = { ...extra }
  if (token) {
    headers['X-SaaSGate-Operator-Token'] = token
  }
  return headers
}
