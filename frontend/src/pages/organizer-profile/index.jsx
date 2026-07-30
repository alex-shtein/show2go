/** Страница профиля организатора. */
import { useNavigate } from 'react-router-dom'
import { Header } from '../../widgets/header'
import { OrganizerProfile } from '../../widgets/organizer-profile'

export function OrganizerProfilePage() {
  const navigate = useNavigate()
  return (
    <>
      <Header title="События" onBack={() => navigate(-1)} backLabel="Назад" />
      <OrganizerProfile />
    </>
  )
}
