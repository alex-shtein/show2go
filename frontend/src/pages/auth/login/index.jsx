/** Страница входа. */
import { AuthLayout } from '../AuthLayout'
import { LoginForm } from '../../../features/auth-by-email'

export function LoginPage() {
  return (
    <AuthLayout title="Добро пожаловать" note="Войдите, чтобы покупать билеты и управлять мероприятиями">
      <LoginForm />
    </AuthLayout>
  )
}
