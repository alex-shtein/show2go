/** Страница модерации мероприятий. */
import { Header } from '../../../widgets/header'
import { ModerationQueue } from '../../../widgets/moderation-queue'

export function AdminModerationPage() {
  return (
    <>
      <Header admin title="Модерация" />
      <div className="app-main-body">
        <ModerationQueue />
      </div>
    </>
  )
}
