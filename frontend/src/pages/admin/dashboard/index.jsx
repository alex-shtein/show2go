/** Страница дашборда администратора. */
import { Header } from '../../../widgets/header'
import { DashboardStats } from '../../../widgets/dashboard-stats'

export function AdminDashboardPage() {
  return (
    <>
      <Header admin title="Дашборд" />
      <div className="app-main-body">
        <DashboardStats />
      </div>
    </>
  )
}
