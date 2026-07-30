/** Универсальная shell-обёртка: сайдбар + main. Скролл — внешний (документа). */
import { useEffect } from 'react'
import { Outlet, Link, useLocation } from 'react-router-dom'
import { Sidebar, useSidebar } from '../../widgets/sidebar'

function Logo() {
  return (
    <div className="logo-col">
      <Link to="/events" className="logo-link">
        <svg viewBox="0 0 100 28" fill="none" xmlns="http://www.w3.org/2000/svg" className="logo-svg">
          <circle cx="6"  cy="14" r="5.5" fill="#aa3bff" opacity="0.9"/>
          <circle cx="14" cy="8"  r="3.5" fill="#c084fc" opacity="0.75"/>
          <circle cx="14" cy="20" r="2.5" fill="#aa3bff" opacity="0.55"/>
          <circle cx="20" cy="13" r="1.8" fill="#c084fc" opacity="0.45"/>
          <circle cx="9"  cy="4"  r="1.5" fill="#aa3bff" opacity="0.35"/>
          <g className="logo-text">
            <text x="25" y="19" fontFamily="system-ui,-apple-system,sans-serif" fontWeight="800" fontSize="14" fill="#aa3bff" letterSpacing="-0.3">Show2Go</text>
          </g>
        </svg>
      </Link>
    </div>
  )
}

export function Layout({ mainClass = 'app-main' }) {
  const { collapsed } = useSidebar()
  const { pathname } = useLocation()

  // Скролл внешний (документа), React Router его не сбрасывает — при смене
  // страницы прокручиваем окно наверх, чтобы новая страница открывалась сверху.
  useEffect(() => {
    window.scrollTo({ top: 0 })
  }, [pathname])

  return (
    <div className="shell">
      <div className="shell-inner" data-collapsed={collapsed ? 'true' : undefined}>
        <div className="shell-sidebar">
          <Logo />
          <Sidebar />
        </div>
        <main className={mainClass}>
          <Outlet />
        </main>
      </div>
    </div>
  )
}
