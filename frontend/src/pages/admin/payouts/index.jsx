/** Раздел «Выплаты» — сводка по прошедшим событиям для ручного перевода. */
import { Header } from '../../../widgets/header'
import { PayoutsList } from '../../../widgets/payouts-list'

export function AdminPayoutsPage() {
  return (
    <>
      <Header admin title="Выплаты" />
      <PayoutsList />
    </>
  )
}
