import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { Providers } from './app/providers'
import { Router } from './app/router'

// Глобальные стили — переменные/reset и оболочка приложения
import './app/styles/index.css'
import './app/styles/layout.css'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <Providers>
      <Router />
    </Providers>
  </StrictMode>,
)
