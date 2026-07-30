/** Страница запроса сброса пароля. */
import { AuthLayout } from '../AuthLayout'
import { ForgotPasswordForm } from '../../../features/reset-password'

export function ForgotPasswordPage() {
  return (
    <AuthLayout title="Забыли пароль?" note="Укажите email — мы отправим ссылку для восстановления">
      <ForgotPasswordForm />
    </AuthLayout>
  )
}
