/** Левый сайдбар с навигацией. */
import { useLayoutEffect } from 'react'
import { NavLink, useNavigate, useMatch } from 'react-router-dom'
import {
  RiCalendarEventLine, RiTicketLine, RiHeartLine,
  RiUserLine, RiArrowLeftSLine, RiArrowRightSLine,
  RiDashboardLine, RiFileList3Line, RiShieldCheckLine,
  RiTeamLine, RiGroupLine, RiSettings3Line, RiRefund2Line,
  RiWallet3Line,
} from 'react-icons/ri'
import { useAuth } from '../../../../entities/user/model/auth-context'
import { useSidebar } from '../../model/sidebar-context'
import styles from './Sidebar.module.css'

const USER_ITEMS = [
  { label: 'События',   to: '/events',    icon: RiCalendarEventLine, public: true },
  { label: 'Билеты',    to: '/tickets',   icon: RiTicketLine },
  { label: 'Избранное', to: '/favorites', icon: RiHeartLine },
  { label: 'Профиль',   to: '/profile',   icon: RiUserLine },
]

// Единый список в нужном порядке; super — виден только суперадмину.
const ADMIN_ITEMS = [
  { label: 'Панель',         to: '/admin/dashboard',          icon: RiDashboardLine   },
  { label: 'Заявки',         to: '/admin/organizer-requests', icon: RiFileList3Line   },
  { label: 'Модерация',      to: '/admin/moderation',         icon: RiShieldCheckLine },
  { label: 'Администраторы', to: '/admin/admins',             icon: RiTeamLine,       super: true },
  { label: 'Пользователи',   to: '/admin/accounts',           icon: RiGroupLine       },
  { label: 'Возвраты',       to: '/admin/refund-requests',    icon: RiRefund2Line     },
  { label: 'Выплаты',        to: '/admin/payouts',            icon: RiWallet3Line     },
  { label: 'Платформа',      to: '/admin/settings',           icon: RiSettings3Line,  super: true },
]

// Структурная часть строки кнопки (без текста), px:
//   nav padding 8+8, item padding-left 11/14, icon 28, gap 16, padding-right 14.
// Берём с небольшим запасом — см. Sidebar.module.css.
const ITEM_STRUCT_PX = 90
let _measureCanvas

/** Считает ширину sidebar по самой длинной метке меню и кладёт в --sidebar-w-auto. */
function applySidebarWidth(labels) {
  if (typeof document === 'undefined') return
  const measure = () => {
    _measureCanvas ||= document.createElement('canvas')
    const ctx = _measureCanvas.getContext('2d')
    ctx.font = '700 20px Manrope, system-ui, sans-serif' // активный пункт bold — худший случай
    const all = [...labels, 'Свернуть']                  // toggle в развёрнутом виде
    const widest = Math.max(...all.map(l => ctx.measureText(l).width))
    document.documentElement.style.setProperty('--sidebar-w-auto', `${Math.ceil(widest) + ITEM_STRUCT_PX}px`)
  }
  measure()
  document.fonts?.ready.then(measure) // пересчёт, когда Manrope догрузится
}

export function Sidebar() {
  const { account } = useAuth()
  const navigate = useNavigate()
  const { collapsed, toggle } = useSidebar()
  const isAdmin = useMatch('/admin/*')

  const items = isAdmin
    ? ADMIN_ITEMS.filter(i => !i.super || account?.role === 'superadmin')
    : USER_ITEMS

  const menuKey = items.map(i => i.label).join('|')
  useLayoutEffect(() => {
    applySidebarWidth(menuKey.split('|'))
  }, [menuKey])

  function handleClick(e, to, isPublic) {
    if (!isPublic && !account) {
      e.preventDefault()
      navigate(`/auth/login?returnTo=${encodeURIComponent(to)}`)
    }
  }

  return (
    <nav className={`${styles.nav}${collapsed ? ' ' + styles.navCollapsed : ''}`}>
      <div className={styles.list}>
        {items.map(({ label, to, icon: Icon, public: isPublic }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) => `${styles.item}${isActive ? ' active' : ''}`}
            onClick={e => handleClick(e, to, isPublic)}
            end={to === '/'}
          >
            <Icon className={styles.icon} />
            <span className={styles.label}>{label}</span>
          </NavLink>
        ))}
      </div>

      <button className={styles.toggle} onClick={toggle} title={collapsed ? 'Развернуть' : 'Свернуть'}>
        {collapsed ? <RiArrowRightSLine /> : <RiArrowLeftSLine />}
        <span className={styles.label}>{collapsed ? 'Развернуть' : 'Свернуть'}</span>
      </button>
    </nav>
  )
}
