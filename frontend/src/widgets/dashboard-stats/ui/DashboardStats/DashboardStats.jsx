/** Статистика admin-дашборда: аккаунты, очереди, баланс в системе, профиль. */
import { useState, useEffect } from 'react'
import {
  RiUserStarLine,
  RiShieldUserLine,
  RiVipCrownLine,
  RiProhibitedLine,
  RiTimeLine,
  RiMoneyDollarCircleLine,
  RiCalendarEventLine,
  RiTeamLine,
} from 'react-icons/ri'
import { getAllAccounts } from '../../../../entities/user/api/admin'
import { getOrganizerRequests } from '../../../../entities/organizer/api/admin'
import { getPendingEvents } from '../../../../entities/event/api/admin'
import { useAuth } from '../../../../entities/user/model/auth-context'
import styles from './DashboardStats.module.css'

function StatCard({ icon: Icon, iconColor, label, value, loading }) {
  return (
    <div className={styles.stat}>
      <div className={styles.statIcon} style={{ color: iconColor }}>
        <Icon />
      </div>
      <div className={styles.statBody}>
        <div className={styles.statValue}>
          {loading ? <span className={styles.skeleton} /> : (value ?? 0)}
        </div>
        <div className={styles.statLabel}>{label}</div>
      </div>
    </div>
  )
}

function BreakdownBar({ items }) {
  const total = items.reduce((s, i) => s + i.count, 0)
  if (!total) return null
  return (
    <div className={styles.breakdown}>
      <div className={styles.bar}>
        {items.map((item, i) => (
          <div
            key={i}
            className={styles.barSegment}
            style={{ width: `${(item.count / total) * 100}%`, background: item.color }}
            title={`${item.label}: ${item.count}`}
          />
        ))}
      </div>
      <div className={styles.barLegend}>
        {items.map((item, i) => (
          <span key={i} className={styles.barLegendItem}>
            <span className={styles.barDot} style={{ background: item.color }} />
            {item.label} — {item.count}
          </span>
        ))}
      </div>
    </div>
  )
}

function formatCoins(n) {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`
  return String(Math.round(n))
}

export function DashboardStats() {
  const { account } = useAuth()
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [me, setMe] = useState(null)

  useEffect(() => {
    async function load() {
      setLoading(true)
      const [accounts, pendingRequests, pendingEvents] = await Promise.all([
        getAllAccounts().catch(() => []),
        getOrganizerRequests('pending').then(d => Array.isArray(d) ? d.length : 0).catch(() => 0),
        getPendingEvents().then(d => Array.isArray(d) ? d.length : 0).catch(() => 0),
      ])

      const list = Array.isArray(accounts) ? accounts : []
      const myRecord = list.find(a => a.id === account?.account_id)
      setMe(myRecord ?? null)

      setStats({
        total:       list.length,
        users:       list.filter(a => a.role === 'user' && !a.is_organizer).length,
        organizers:  list.filter(a => a.is_organizer).length,
        admins:      list.filter(a => a.role === 'admin').length,
        superadmins: list.filter(a => a.role === 'superadmin').length,
        banned:      list.filter(a => a.is_banned).length,
        pendingRequests,
        pendingEvents,
        totalShowcash: list.reduce((s, a) => s + (Number(a.showcash_balance) || 0), 0),
      })
      setLoading(false)
    }
    load()
  }, [])

  const isSuperadmin = account?.role === 'superadmin'
  const roleLabel = isSuperadmin ? 'Суперадмин' : 'Администратор'
  const roleBadgeKey = isSuperadmin ? 'badgeApproved' : 'badgePending'

  return (
    <div className={`app-main-body ${styles.body}`}>

      <div className={styles.sectionLabel}>Аккаунты</div>
      <div className={styles.statsRow}>
        <StatCard icon={RiTeamLine}      iconColor="var(--accent)" label="Всего аккаунтов"  value={stats?.total}       loading={loading} />
        <StatCard icon={RiUserStarLine}  iconColor="#4ade80"        label="Организаторы"     value={stats?.organizers}  loading={loading} />
        <StatCard icon={RiShieldUserLine} iconColor="#f59e0b"       label="Администраторы"   value={stats?.admins}      loading={loading} />
        {isSuperadmin && (
          <StatCard icon={RiVipCrownLine} iconColor="#a78bfa"       label="Суперадмины"      value={stats?.superadmins} loading={loading} />
        )}
        <StatCard icon={RiProhibitedLine} iconColor="#f4212e"       label="Заблокированы"    value={stats?.banned}      loading={loading} />
      </div>

      {!loading && stats && (
        <BreakdownBar items={[
          { label: 'Пользователи',   count: stats.users,                          color: '#60a5fa' },
          { label: 'Организаторы',   count: stats.organizers,                     color: '#4ade80' },
          { label: 'Администраторы', count: stats.admins + stats.superadmins,     color: '#f59e0b' },
        ]} />
      )}

      <div className={styles.sectionLabel}>Очереди на рассмотрение</div>
      <div className={styles.statsRow}>
        <StatCard icon={RiTimeLine}          iconColor="#f59e0b" label="Заявок организаторов" value={stats?.pendingRequests} loading={loading} />
        <StatCard icon={RiCalendarEventLine} iconColor="#818cf8" label="Событий на модерации" value={stats?.pendingEvents}   loading={loading} />
      </div>

      <div className={styles.sectionLabel}>Баланс в системе</div>
      <div className={styles.statsRow}>
        <StatCard
          icon={RiMoneyDollarCircleLine}
          iconColor="#34d399"
          label="ShowCash в обороте"
          value={loading ? null : formatCoins(stats?.totalShowcash ?? 0)}
          loading={loading}
        />
      </div>

      <div className={styles.sectionLabel}>Ваш профиль</div>
      <div className={styles.profileRow}>
        <div className={styles.profileCard}>
          <div className={styles.profileName}>
            {me?.username ? `@${me.username}` : me?.email ?? '—'}
          </div>
          <span className={`${styles.badge} ${styles[roleBadgeKey]}`}>{roleLabel}</span>
        </div>
      </div>

    </div>
  )
}
