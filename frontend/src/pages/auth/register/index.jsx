/** Страница регистрации. */
import { AuthLayout } from '../AuthLayout'
import { RegisterForm } from '../../../features/register'

export function RegisterPage() {
  return (
    <AuthLayout title="Создайте аккаунт" note="Регистрируйтесь бесплатно и начните пользоваться Show2Go">
      <RegisterForm />
    </AuthLayout>
  )
}
