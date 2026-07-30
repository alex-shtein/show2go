/** Все провайдеры контекстов приложения. */
import { BrowserRouter } from 'react-router-dom'
import { ThemeProvider } from '../features/change-theme'
import { SidebarProvider } from '../widgets/sidebar'
import { AuthProvider } from '../entities/user'
import { FavoritesProvider } from '../features/add-to-favorites'

export function Providers({ children }) {
  return (
    <BrowserRouter>
      <ThemeProvider>
        <SidebarProvider>
          <AuthProvider>
            <FavoritesProvider>
              {children}
            </FavoritesProvider>
          </AuthProvider>
        </SidebarProvider>
      </ThemeProvider>
    </BrowserRouter>
  )
}
