/** API билетов — операции пользователя. */
import { apiFetch } from '../../../shared/api/client'

export function getMyTickets({ limit = 20, offset = 0 } = {}) {
  return apiFetch(`/tickets/me?limit=${limit}&offset=${offset}`)
}

export function purchaseTicket({ eventId, tierId, useShowcash = false }) {
  return apiFetch('/tickets/', {
    method: 'POST',
    body: JSON.stringify({ event_id: eventId, tier_id: tierId, use_showcash: useShowcash }),
  })
}

/** Статус платёжного заказа (poll со страницы результата оплаты). */
export function getPurchaseOrder(orderId) {
  return apiFetch(`/tickets/orders/${orderId}`)
}

/** Запросить возврат билета. */
export function requestRefund(ticketId, reason = null) {
  return apiFetch(`/tickets/${ticketId}/refund-request`, {
    method: 'POST',
    body: JSON.stringify({ reason }),
  })
}

/** Мои заявки на возврат. */
export function getMyRefundRequests() {
  return apiFetch('/tickets/refund-requests/me')
}
