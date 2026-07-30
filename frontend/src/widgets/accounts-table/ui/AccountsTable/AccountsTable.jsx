/** Таблица аккаунтов с поиском и серверной пагинацией. */
import { useState, useRef, useLayoutEffect } from 'react'
import { RiUserLine, RiCalendarLine } from 'react-icons/ri'
import { getAllAccounts } from '../../../../entities/user/api/admin'
import { EmptyState } from '../../../../shared/ui/EmptyState'
import { SearchInput } from '../../../../shared/ui/SearchInput'
import { AccountActions } from '../../../../features/manage-account'
import { useInfiniteScroll } from '../../../../shared/lib/hooks/useInfiniteScroll'
import { ShowMoreButton } from '../../../../shared/ui/ShowMoreButton'
import { useDebouncedValue } from '../../../../shared/lib/hooks/useDebouncedValue'
import { formatDateNumeric } from '../../../../shared/lib/dateUtils'
import { TableSkeleton } from '../../../../shared/ui/Skeleton'
import styles from './AccountsTable.module.css'

function AccountRow({ account, onUpdated }) {
  const scrollRef = useRef(null)

  useLayoutEffect(() => {
    const el = scrollRef.current
    if (!el) return
    function onWheel(e) {
      if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) return
      e.preventDefault()
      el.scrollLeft += e.deltaY
    }
    el.addEventListener('wheel', onWheel, { passive: false })
    return () => el.removeEventListener('wheel', onWheel)
  }, [])

  return (
    <div className={styles.row}>
      <div ref={scrollRef} className={styles.rowScroll}>
        <div className={styles.rowContent}>
          <div className={`${styles.col} ${styles.colEmail}`}>
            <span style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <RiUserLine className={styles.emailIcon} style={{ color: 'var(--text-muted)', fontSize: '15px', flexShrink: 0 }} />
              {account.email}
            </span>
          </div>
          <div className={`${styles.col} ${styles.colUsername}`} data-label="Username">
            {account.username}
          </div>
          <div className={`${styles.col} ${styles.colType}`} data-label="Тип">
            {account.is_organizer
              ? <span className={`${styles.badge} ${styles.badgeApproved}`}>Организатор</span>
              : <span className={`${styles.badge} ${styles.badgeNeutral}`}>Обычный</span>
            }
          </div>
          <div className={`${styles.col} ${styles.colDate}`} data-label="Зарегистрирован">
            <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
              <RiCalendarLine style={{ flexShrink: 0 }} />
              {formatDateNumeric(account.created_at)}
            </span>
          </div>
        </div>

        <div className={styles.rowActions}>
          <AccountActions account={account} onUpdated={onUpdated} />
        </div>
      </div>
    </div>
  )
}

const COLUMNS = ['Email', 'Username', 'Тип', 'Зарегистрирован']

export function AccountsTable() {
  const [searchInput, setSearchInput] = useState('')
  const [reloadKey, setReloadKey] = useState(0)
  const [search, flushSearch] = useDebouncedValue(searchInput, 350)

  const { items: accounts, loading, error, hasMore, loadMore, loadingMore } = useInfiniteScroll(
    ({ limit, offset }) => getAllAccounts({ limit, offset, search: search.trim() || undefined }),
    [search, reloadKey],
  )

  // Префиксный поиск (с начала строки) по username или email — как у админов.
  const q = search.trim().toLowerCase()
  const displayed = q
    ? accounts.filter(a => a.username?.toLowerCase().startsWith(q) || a.email?.toLowerCase().startsWith(q))
    : accounts

  return (
    <div className="app-main-body" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
      <SearchInput
        value={searchInput}
        onChange={setSearchInput}
        placeholder="Поиск по username или email…"
        onEnter={flushSearch}
      />

      {loading && <TableSkeleton columns={4} rows={8} />}
      {error && <div className={styles.error}>{error}</div>}

      {!loading && !error && displayed.length === 0 && (
        <EmptyState icon={<RiUserLine />} title={search ? 'Ничего не найдено' : 'Нет пользователей'} />
      )}

      {!loading && !error && displayed.length > 0 && (
        <div className={styles.list}>
          <div className={styles.header}>
            {COLUMNS.map(col => <div key={col} className={styles.colHead}>{col}</div>)}
          </div>
          {displayed.map(a => (
            <AccountRow key={a.id} account={a} onUpdated={() => setReloadKey(k => k + 1)} />
          ))}
        </div>
      )}

      {!loading && !error && hasMore && <ShowMoreButton onClick={loadMore} loading={loadingMore} />}
    </div>
  )
}
