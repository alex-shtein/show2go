/** Страница заявок на статус организатора. */
import { Header } from '../../../widgets/header'
import { OrganizerRequestsList } from '../../../widgets/organizer-requests-list'

export function AdminOrganizerRequestsPage() {
  return (
    <>
      <Header admin title="Заявки организаторов" />
      <div className="app-main-body">
        <OrganizerRequestsList />
      </div>
    </>
  )
}
