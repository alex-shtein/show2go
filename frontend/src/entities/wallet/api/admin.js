/** API кошелька — административные операции (настройки платформы). */
import { apiFetch } from '../../../shared/api/client'

export function getCashbackPercent() {
  return apiFetch('/admin/platform/cashback')
}

export function setCashbackPercent(percent) {
  return apiFetch('/admin/platform/cashback', {
    method: 'PUT',
    body: JSON.stringify({ cashback_percent: percent }),
  })
}

export function getCommissionPercent() {
  return apiFetch('/admin/platform/commission')
}

export function setCommissionPercent(percent) {
  return apiFetch('/admin/platform/commission', {
    method: 'PUT',
    body: JSON.stringify({ commission_percent: percent }),
  })
}
