/** Страница подтверждения email. */
import { AuthLayout } from '../AuthLayout'
import { VerifyForm } from '../../../features/verify-email'

export function VerifyPage() {
  return (
    <AuthLayout title="Подтвердите email" note="Введите код из письма, которое мы отправили на вашу почту">
      <VerifyForm />
    </AuthLayout>
  )
}
