/** Страница управления ролями администраторов. Только для superadmin. */
import { useState, useEffect, useCallback, useRef, useLayoutEffect, useMemo } from 'react'
import { RiShieldStarLine, RiShieldCheckLine, RiCalendarLine, RiUserAddLine, RiSearchLine, RiUserLine } from 'react-icons/ri'
import { Header } from '../../../widgets/header'
import { getAdmins, getAllAccounts, setRole } from '../../../entities/user/api/admin'
import { useAuth } from '../../../entities/user/model/auth-context'
import { formatDateNumeric } from '../../../shared/lib/dateUtils'
import { EmptyState } from '../../../shared/ui/EmptyState'
import { SearchInput } from '../../../shared/ui/SearchInput'
import { useDebouncedValue } from '../../../shared/lib/hooks/useDebouncedValue'
import { TableSkeleton } from '../../../shared/ui/Skeleton'
import styles from './Admins.module.css'

const ACTIONS_WIDTH = 160

function AdminRow({ account, isSelf, onUpdated }) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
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

  const isSupadmin = account.role === 'superadmin'
  const isAdmin = account.role === 'admin' || isSupadmin

  async function changeRole(newRole) {
    setLoading(true)
    setError(null)
    scrollRef.current?.scrollTo({ left: 0, behavior: 'smooth' })
    try {
      await setRole(account.id, newRole)
      onUpdated()
    } catch (err) {
      setError(err.message)
      setLoading(false)
    }
  }

  const roleIcon = isSupadmin
    ? <RiShieldStarLine style={{ color: 'var(--accent)', fontSize: '16px', flexShrink: 0 }} />
    : account.role === 'admin'
      ? <RiShieldCheckLine style={{ color: 'var(--warning, #f59e0b)', fontSize: '16px', flexShrink: 0 }} />
      : <RiUserLine style={{ color: 'var(--text-muted)', fontSize: '16px', flexShrink: 0 }} />

  const roleBadge = isSupadmin
    ? <span className={`${styles.badge} ${styles.badgeSuperadmin}`}>superadmin</span>
    : account.role === 'admin'
      ? <span className={`${styles.badge} ${styles.badgeAdmin}`}>admin</span>
      : <span className={`${styles.badge} ${styles.badgeNeutral}`}>пользователь</span>

  return (
    <div className={styles.row}>
      <div ref={scrollRef} className={styles.rowScroll}>
        <div className={styles.rowContent}>
          <div className={`${styles.col} ${styles.colEmail}`}>
            <span style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              {roleIcon}
              {account.email}
            </span>
            {error && <div style={{ fontSize: '12px', color: 'var(--danger)', marginTop: '4px' }}>{error}</div>}
          </div>
          <div className={`${styles.col} ${styles.colUsername}`} data-label="Username">
            {account.username}
          </div>
          <div className={`${styles.col} ${styles.colType}`} data-label="Роль">
            {roleBadge}
          </div>
          <div className={`${styles.col} ${styles.colDate}`} data-label="Зарегистрирован">
            <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
              <RiCalendarLine style={{ flexShrink: 0 }} />
              {formatDateNumeric(account.created_at)}
            </span>
          </div>
        </div>
        <div className={styles.rowActions} style={{ width: ACTIONS_WIDTH }}>
          {isAdmin ? (
            <button
              className={styles.demoteBtn}
              onClick={() => changeRole('user')}
              disabled={isSelf || isSupadmin || loading}
              title={isSelf ? 'Нельзя изменить свою роль' : isSupadmin ? 'Нельзя изменить superadmin' : ''}
            >
              <RiShieldCheckLine />
              Снять роль
            </button>
          ) : (
            <button
              className={styles.promoteRoleBtn}
              onClick={() => changeRole('admin')}
              disabled={loading}
            >
              <RiUserAddLine />
              Повысить
            </button>
          )}
        </div>
      </div>
    </div>
  )
}

const COLUMNS = ['Email', 'Username', 'Роль', 'Зарегистрирован']

function AdminTable({ rows, me, onUpdated }) {
  return (
    <div className={styles.list}>
      <div className={styles.tableHeader}>
        {COLUMNS.map(col => <div key={col} className={styles.colHead}>{col}</div>)}
      </div>
      {rows.map(a => (
        <AdminRow
          key={a.id}
          account={a}
          isSelf={me?.account_id === String(a.id)}
          onUpdated={onUpdated}
        />
      ))}
    </div>
  )
}

export function AdminAdminsPage() {
  const { account: me } = useAuth()
  const [accounts, setAccounts] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  // Поиск пользователей/админов (как раздел «Пользователи»).
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])
  const [searching, setSearching] = useState(false)
  const [searched, setSearched] = useState(false)
  const [searchError, setSearchError] = useState(null)
  const [debouncedQuery, flushQuery] = useDebouncedValue(query, 350)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await getAdmins()
      setAccounts(Array.isArray(data) ? data : [])
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load])

  // Префиксный поиск (с начала строки) по username или email — как у пользователей.
  const runSearch = useCallback(async (raw) => {
    const q = raw.trim().replace(/^@/, '')
    if (!q) { setResults([]); setSearched(false); setSearchError(null); setSearching(false); return }
    setSearching(true)
    setSearchError(null)
    try {
      const data = await getAllAccounts({ search: q, limit: 20 })
      const ql = q.toLowerCase()
      const filtered = (Array.isArray(data) ? data : []).filter(
        a => a.username?.toLowerCase().startsWith(ql) || a.email?.toLowerCase().startsWith(ql),
      )
      setResults(filtered)
    } catch (err) {
      setSearchError(err.message)
      setResults([])
    } finally {
      setSearching(false)
      setSearched(true)
    }
  }, [])

  useEffect(() => { runSearch(debouncedQuery) }, [debouncedQuery, runSearch])

  // После смены роли в результатах поиска — обновляем и список админов, и сам поиск.
  const handleSearchUpdated = useCallback(() => { load(); runSearch(query) }, [load, runSearch, query])

  const isSearching = query.trim().length > 0

  return (
    <>
      <Header admin title="Управление ролями" />
      <div className="app-main-body" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '20px' }}>
        <div className={styles.promoteBlock}>
          <div className={styles.promoteSearchRow}>
            <SearchInput
              value={query}
              onChange={val => { setQuery(val); setSearchError(null) }}
              placeholder="Поиск по username или email…"
              onEnter={flushQuery}
            />
          </div>
          {searchError && <div className={styles.error}>{searchError}</div>}
        </div>

        {isSearching ? (
          /* Режим поиска: строки-результаты или «Ничего не найдено» (список админов скрыт). */
          results.length > 0 ? (
            <AdminTable rows={results} me={me} onUpdated={handleSearchUpdated} />
          ) : searched && !searching && !searchError ? (
            <EmptyState icon={<RiSearchLine />} title="Ничего не найдено" />
          ) : null
        ) : (
          /* Обычный режим: список текущих администраторов. */
          <>
            {loading && <TableSkeleton columns={4} rows={6} />}
            {error && <div className={styles.error}>{error}</div>}

            {!loading && !error && accounts.length === 0 && (
              <EmptyState icon={<RiShieldStarLine />} title="Нет администраторов" />
            )}

            {!loading && !error && accounts.length > 0 && (
              <AdminTable rows={accounts} me={me} onUpdated={load} />
            )}
          </>
        )}
      </div>
    </>
  )
}
