/** Страница каталога мероприятий. */
import { Header } from '../../widgets/header'
import { EventsCatalog } from '../../widgets/events-catalog'
import { Footer } from '../../widgets/footer'

export function EventsCatalogPage() {
  return (
    <>
      <Header title="События" className="app-header" />
      <div className="page-content">
        <EventsCatalog />
      </div>
      <Footer />
    </>
  )
}
