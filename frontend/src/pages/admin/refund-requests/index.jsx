/** Страница модерации заявок на возврат билетов. */
import { Header } from '../../../widgets/header'
import { RefundRequestsList } from '../../../widgets/refund-requests-list'

export function AdminRefundRequestsPage() {
  return (
    <>
      <Header admin title="Возвраты" />
      <div className="app-main-body">
        <RefundRequestsList />
      </div>
    </>
  )
}
