/** Страница настроек платформы (кэшбэк, комиссия). */
import { Header } from '../../../widgets/header'
import { CashbackForm } from '../../../features/manage-cashback'
import { CommissionForm } from '../../../features/manage-commission'

export function AdminSettingsPage() {
  return (
    <>
      <Header admin title="Настройки" />
      <div className="app-main-body" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
        <CashbackForm />
        <CommissionForm />
      </div>
    </>
  )
}
