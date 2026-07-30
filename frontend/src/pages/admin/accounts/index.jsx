/** Страница управления аккаунтами. */
import { Header } from '../../../widgets/header'
import { AccountsTable } from '../../../widgets/accounts-table'

export function AdminAccountsPage() {
  return (
    <>
      <Header admin title="Аккаунты" />
      <div className="app-main-body">
        <AccountsTable />
      </div>
    </>
  )
}
