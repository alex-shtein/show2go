/** Контекст темы: light / dark / system. */
import { createContext, useContext, useEffect, useState } from 'react'

const ThemeContext = createContext()

// Границ нет: фигуры различаются оттенком. Шкала: bg (страница) →
// bg-card/bg-secondary (поверхность) → bg-input/bg-hover (поля/наведение).
// Тёмно-синяя тема. Чёткие ступени (без чёрного): страница (темнее) →
// панель → карточки → поля/наведение (светлее) — чтобы оттенки различались.
const DARK_VARS = {
  '--bg': '#140f2a',          // панель — глубокий фиолетовый
  '--bg-page': '#0b0818',     // фон страницы (самый тёмный, как тени на фото)
  '--bg-card': '#1c1538',     // карточки (насыщеннее)
  '--bg-secondary': '#1c1538',
  '--bg-hover': '#251d48',    // наведение / поля (как средний тон фото)
  '--bg-input': '#251d48',
  '--ticket-back': '#0e0a1e',
  '--border': 'transparent',
  '--text': '#e4e0f0',
  '--text-muted': '#8880a8',
  '--text-h': '#f0ecfa',
  '--accent': '#aa3bff',
  '--accent-hover': '#8b2de0',
  '--accent-bg': 'rgba(170, 59, 255, 0.1)',
}

const LIGHT_VARS = {
  '--bg': '#ffffff',
  '--bg-page': '#f8f5fd',
  '--bg-card': '#f8fafc',
  '--bg-secondary': '#f8fafc',
  '--bg-hover': '#eef1f5',
  '--bg-input': '#eaeef3',
  '--ticket-back': '#eaeef3',
  '--border': 'transparent',
  '--text': '#0f1419',
  '--text-muted': '#536471',
  '--text-h': '#0f1419',
  '--accent': '#aa3bff',
  '--accent-hover': '#8b2de0',
  '--accent-bg': 'rgba(170, 59, 255, 0.1)',
}

function applyTheme(theme) {
  const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
  const isDark = theme === 'dark' || (theme === 'system' && prefersDark)
  const vars = isDark ? DARK_VARS : LIGHT_VARS
  const root = document.documentElement
  Object.entries(vars).forEach(([k, v]) => root.style.setProperty(k, v))
}

export function ThemeProvider({ children }) {
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'dark')

  useEffect(() => {
    applyTheme(theme)
    localStorage.setItem('theme', theme)
  }, [theme])

  useEffect(() => {
    if (theme !== 'system') return
    const mq = window.matchMedia('(prefers-color-scheme: dark)')
    const handler = () => applyTheme('system')
    mq.addEventListener('change', handler)
    return () => mq.removeEventListener('change', handler)
  }, [theme])

  return (
    <ThemeContext.Provider value={{ theme, setTheme }}>
      {children}
    </ThemeContext.Provider>
  )
}

export const useTheme = () => useContext(ThemeContext)
