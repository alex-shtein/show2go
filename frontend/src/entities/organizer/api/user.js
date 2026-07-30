/** API организатора — пользовательские операции. */
import { apiFetch } from '../../../shared/api/client'

export function getMyOrganizer() {
  return apiFetch('/organizers/me')
}

export function getMyOrganizerRequests() {
  return apiFetch('/organizers/me/requests')
}

export function createOrganizerRequest({
  brand_name, inn, comment,
  legal_name, kpp, settlement_account, bik, bank_name,
}) {
  return apiFetch('/organizers/requests', {
    method: 'POST',
    body: JSON.stringify({
      brand_name, inn, comment,
      // реквизиты для выплат — пустые поля шлём как null, а не ''
      legal_name: legal_name || null,
      kpp: kpp || null,
      settlement_account: settlement_account || null,
      bik: bik || null,
      bank_name: bank_name || null,
    }),
  })
}

export function updateMyOrganizer(data) {
  return apiFetch('/organizers/me', {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function getOrganizerById(accountId) {
  return apiFetch(`/organizers/${accountId}`)
}
