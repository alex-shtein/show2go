/** Форма настройки комиссии площадки (только superadmin). */
import { getCommissionPercent, setCommissionPercent } from '../../../../entities/wallet/api/admin'
import { PercentSettingForm } from '../../../../shared/ui/PercentSettingForm'

export function CommissionForm() {
  return (
    <PercentSettingForm
      title="Комиссия площадки"
      description="Удерживается с полной цены билета. Организатор получает выручку за вычетом этого процента; отчёт агента в разделе «Выплаты» считает по нему."
      valueLabel="Процент комиссии (0–100)"
      valueKey="commission_percent"
      load={getCommissionPercent}
      save={setCommissionPercent}
    />
  )
}
