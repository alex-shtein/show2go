/** API кошелька — история операций пользователя (кэшбэк). */
import { apiFetch } from '../../../shared/api/client'

export function getTransactions({ limit = 20, offset = 0 } = {}) {
  return apiFetch(`/wallet/transactions?limit=${limit}&offset=${offset}`)
}
