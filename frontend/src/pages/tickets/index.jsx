/** Страница билетов пользователя. */
import { Header } from '../../widgets/header'
import { TicketsList } from '../../widgets/tickets-list'
import { Footer } from '../../widgets/footer'

export function TicketsPage() {
  return (
    <>
      <Header title="Билеты" />
      <div className="page-content">
        <TicketsList />
      </div>
      <Footer />
    </>
  )
}
