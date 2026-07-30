/** Утилиты для работы с тарифами события (tiers). */
import { formatTicketPrice } from '../../../shared/lib/dateUtils'

/** Тариф доступен к покупке: продажи открыты и есть свободные места. */
export function isTierAvailable(tier) {
  return !!tier?.is_open && Number(tier?.left) > 0
}

/** Открытые по продажам тарифы (is_open). */
export function openTiers(tiers = []) {
  return (tiers ?? []).filter(t => t?.is_open)
}

/** Минимальная цена среди открытых тарифов (для «от X», сортировки и фильтра).
 *  Если открытых нет — берём минимум по всем. */
export function minTierPrice(tiers = []) {
  const pool = openTiers(tiers)
  const src = pool.length ? pool : (tiers ?? [])
  if (!src.length) return 0
  return Math.min(...src.map(t => Number(t.price)))
}

/** Метка цены: один тариф → его цена; несколько → «от {минимум по открытым}». */
export function tierPriceLabel(tiers = []) {
  const list = tiers ?? []
  if (!list.length) return '—'
  if (list.length === 1) return formatTicketPrice(list[0].price)
  return formatTicketPrice(minTierPrice(list), { from: true })
}

/** Суммарные места по всем тарифам. */
export function tierTotals(tiers = []) {
  return (tiers ?? []).reduce(
    (acc, t) => ({ left: acc.left + Number(t.left ?? 0), total: acc.total + Number(t.total ?? 0) }),
    { left: 0, total: 0 },
  )
}
