/** Конфигурация маршрутов приложения. */
import { lazy, Suspense } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from '../entities/user/model/auth-context'
import { Layout } from './layouts/Layout'
import { AuthLayout } from './layouts/AuthLayout'
import { ProtectedRoute } from './layouts/ProtectedRoute'
import { BannedOverlay } from './BannedOverlay'
import { CookieConsent } from '../shared/ui/CookieConsent/CookieConsent'
import { CookiePolicyPage } from '../pages/cookie-policy'
import { OrganizerAgreementPage } from '../pages/organizer-agreement'
import { UserAgreementPage } from '../pages/user-agreement'
import { PrivacyPolicyPage } from '../pages/privacy-policy'

import { ScannerPage } from '../pages/scanner'
import { EventsCatalogPage } from '../pages/events-catalog'
import { EventDetailPage } from '../pages/event-detail'
import { EventEditorPage } from '../pages/event-editor'
import { OrganizerApplyPage } from '../pages/organizer-apply'
import { OrganizerProfilePage } from '../pages/organizer-profile'
import { ProfilePage } from '../pages/profile'
import { TicketsPage } from '../pages/tickets'
import { FavoritesPage } from '../pages/favorites'
import { PaymentResultPage } from '../pages/payment-result'

import { LoginPage } from '../pages/auth/login'
import { RegisterPage } from '../pages/auth/register'
import { VerifyPage } from '../pages/auth/verify'
import { ForgotPasswordPage } from '../pages/auth/forgot-password'
import { ResetPasswordPage } from '../pages/auth/reset-password'

const AdminDashboardPage         = lazy(() => import('../pages/admin/dashboard').then(m => ({ default: m.AdminDashboardPage })))
const AdminAccountsPage          = lazy(() => import('../pages/admin/accounts').then(m => ({ default: m.AdminAccountsPage })))
const AdminModerationPage        = lazy(() => import('../pages/admin/moderation').then(m => ({ default: m.AdminModerationPage })))
const AdminOrganizerRequestsPage = lazy(() => import('../pages/admin/organizer-requests').then(m => ({ default: m.AdminOrganizerRequestsPage })))
const AdminRefundRequestsPage    = lazy(() => import('../pages/admin/refund-requests').then(m => ({ default: m.AdminRefundRequestsPage })))
const AdminPayoutsPage           = lazy(() => import('../pages/admin/payouts').then(m => ({ default: m.AdminPayoutsPage })))
const AdminAdminsPage            = lazy(() => import('../pages/admin/admins').then(m => ({ default: m.AdminAdminsPage })))
const AdminSettingsPage          = lazy(() => import('../pages/admin/settings').then(m => ({ default: m.AdminSettingsPage })))

export function Router() {
  const { account, isBanned } = useAuth()

  return (
    <>
      {isBanned && <BannedOverlay />}
      <CookieConsent />
      <Routes>
        {/* Публичный сканер — без layout и авторизации */}
        <Route path="/scan/:token" element={<ScannerPage />} />
        <Route path="/cookie-policy" element={<CookiePolicyPage />} />
        <Route path="/organizer-agreement" element={<OrganizerAgreementPage />} />
        <Route path="/user-agreement" element={<UserAgreementPage />} />
        <Route path="/privacy-policy" element={<PrivacyPolicyPage />} />

        {/* Каталог событий */}
        <Route element={<Layout />}>
          <Route path="/" element={<Navigate to="/events" replace />} />
          <Route path="/events" element={<EventsCatalogPage />} />
          <Route path="/search" element={<EventsCatalogPage />} />
        </Route>

        {/* Авторизация и заявка организатора — без сайдбара */}
        <Route element={<AuthLayout />}>
          <Route path="/auth/login" element={account ? <Navigate to="/events" replace /> : <LoginPage />} />
          <Route path="/auth/register" element={account ? <Navigate to="/events" replace /> : <RegisterPage />} />
          <Route path="/auth/verify" element={account ? <Navigate to="/events" replace /> : <VerifyPage />} />
          <Route path="/auth/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/auth/reset-password" element={<ResetPasswordPage />} />
          <Route path="/organizer/apply" element={<OrganizerApplyPage />} />
        </Route>

        {/* Стандартный layout */}
        <Route element={<Layout />}>
          <Route path="/events/:id" element={<EventDetailPage />} />
          <Route path="/organizers/:id" element={<OrganizerProfilePage />} />

          <Route element={<ProtectedRoute />}>
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/tickets" element={<TicketsPage />} />
            <Route path="/favorites" element={<FavoritesPage />} />
            <Route path="/payment/result" element={<PaymentResultPage />} />
            <Route path="/events/create" element={<EventEditorPage />} />
            <Route path="/events/my/:id/edit" element={<EventEditorPage />} />
          </Route>
        </Route>

        {/* Admin-панель */}
        <Route element={<ProtectedRoute role="admin" />}>
          <Route element={<Layout />}>
            <Route path="/admin" element={<Navigate to="/admin/dashboard" replace />} />
            <Route path="/admin/dashboard" element={<Suspense fallback={null}><AdminDashboardPage /></Suspense>} />
            <Route path="/admin/accounts" element={<Suspense fallback={null}><AdminAccountsPage /></Suspense>} />
            <Route path="/admin/moderation" element={<Suspense fallback={null}><AdminModerationPage /></Suspense>} />
            <Route path="/admin/organizer-requests" element={<Suspense fallback={null}><AdminOrganizerRequestsPage /></Suspense>} />
            <Route path="/admin/refund-requests" element={<Suspense fallback={null}><AdminRefundRequestsPage /></Suspense>} />
            <Route path="/admin/payouts" element={<Suspense fallback={null}><AdminPayoutsPage /></Suspense>} />
            <Route path="/admin/admins" element={<Suspense fallback={null}><AdminAdminsPage /></Suspense>} />
            <Route path="/admin/settings" element={<Suspense fallback={null}><AdminSettingsPage /></Suspense>} />
          </Route>
        </Route>
      </Routes>
    </>
  )
}
