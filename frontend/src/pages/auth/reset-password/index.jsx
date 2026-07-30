/** Страница установки нового пароля. */
import { AuthLayout } from '../AuthLayout'
import { ResetPasswordForm } from '../../../features/reset-password'

export function ResetPasswordPage() {
  return (
    <AuthLayout title="Новый пароль" note="Придумайте надёжный пароль для вашего аккаунта">
      <ResetPasswordForm />
    </AuthLayout>
  )
}
