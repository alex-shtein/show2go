/** Страница создания / редактирования мероприятия. */
import { Header } from '../../widgets/header'
import { EventEditorForm } from '../../widgets/event-editor-form'

export function EventEditorPage() {
  return (
    <>
      <Header title="Профиль" onBack={() => window.history.back()} backLabel="Назад" />
      <EventEditorForm />
    </>
  )
}
