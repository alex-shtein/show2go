/** Страница профиля пользователя. */
import { Header } from '../../widgets/header'
import { ProfileOverview } from '../../widgets/profile-overview'
import { Footer } from '../../widgets/footer'

export function ProfilePage() {
  return (
    <>
      <Header title="Профиль" />
      <div className="page-content">
        <ProfileOverview />
      </div>
      <Footer />
    </>
  )
}
