import { timingSafeEqual } from 'node:crypto'

export function normalizeDigits(value) {
  return String(value || '').replace(/\D/g, '')
}

export function authorizedSender(rawAllowlist, sender) {
  const allowed = new Set(
    String(rawAllowlist || '')
      .split(',')
      .map(normalizeDigits)
      .filter(Boolean),
  )
  return allowed.size > 0 && allowed.has(normalizeDigits(sender))
}

export function secretMatches(expected, supplied) {
  const left = Buffer.from(String(expected || ''))
  const right = Buffer.from(String(supplied || ''))
  return left.length > 0 && left.length === right.length && timingSafeEqual(left, right)
}

export function inboundMessage(payload) {
  const message = payload?.message || {}
  return {
    from: normalizeDigits(message.from),
    name: String(message.name || ''),
    id: String(message.id || ''),
    type: String(message.type || ''),
    timestamp: String(message.timestamp || ''),
    text: String(message.text || '').trim(),
  }
}
