/** API билетов — операции организатора и администратора. */
import { apiFetch } from '../../../shared/api/client'

export function getEventTickets(eventId) {
  return apiFetch(`/tickets/by-event/${eventId}`)
}

export function scanTicket(qrToken, eventId) {
  return apiFetch(`/scanner/events/${eventId}/scan`, {
    method: 'POST',
    body: JSON.stringify({ qr_token: qrToken }),
  })
}

export function getScannerLinks(eventId) {
  return apiFetch(`/scanner/events/${eventId}/links`)
}

export function createScannerLink(eventId, name = null) {
  return apiFetch(`/scanner/events/${eventId}/links`, {
    method: 'POST',
    body: JSON.stringify({ name }),
  })
}

export function deactivateScannerLink(eventId, linkId) {
  return apiFetch(`/scanner/events/${eventId}/links/${linkId}`, { method: 'DELETE' })
}

// ── Возвраты (модерация в админке) ──────────────────────────────────────────

export function getRefundRequests({ status = 'new', limit = 20, offset = 0 } = {}) {
  return apiFetch(`/admin/refund-requests/?status=${status}&limit=${limit}&offset=${offset}`)
}

export function confirmRefundRequest(requestId) {
  return apiFetch(`/admin/refund-requests/${requestId}/confirm`, { method: 'POST' })
}

export function rejectRefundRequest(requestId, adminComment = null) {
  return apiFetch(`/admin/refund-requests/${requestId}/reject`, {
    method: 'POST',
    body: JSON.stringify({ admin_comment: adminComment }),
  })
}

// ── Выплаты: только чтение, сводка по прошедшим событиям ─────────────────────

export function getPayoutEvents({ onlyFinished = true } = {}) {
  return apiFetch(`/admin/payouts/events?only_finished=${onlyFinished}`)
}

export function getEventAgentReport(eventId) {
  return apiFetch(`/admin/payouts/events/${eventId}/report`)
}

/** Отметить событие выплаченным (памятка; денег не двигает). */
export function markPayoutPaid(eventId) {
  return apiFetch(`/admin/payouts/events/${eventId}/mark-paid`, { method: 'POST' })
}

/** Снять отметку «выплачено». */
export function unmarkPayoutPaid(eventId) {
  return apiFetch(`/admin/payouts/events/${eventId}/unmark-paid`, { method: 'POST' })
}
