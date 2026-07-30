/** Страница избранных мероприятий. */
import { Header } from '../../widgets/header'
import { FavoritesList } from '../../widgets/favorites-list'
import { Footer } from '../../widgets/footer'

export function FavoritesPage() {
  return (
    <>
      <Header title="Избранное" />
      <div className="page-content">
        <FavoritesList />
      </div>
      <Footer />
    </>
  )
}
