/** Форма настройки глобального процента кэшбэка (только superadmin). */
import { getCashbackPercent, setCashbackPercent } from '../../../../entities/wallet/api/admin'
import { PercentSettingForm } from '../../../../shared/ui/PercentSettingForm'

export function CashbackForm() {
  return (
    <PercentSettingForm
      title="Глобальный кэшбэк"
      description="Применяется ко всем покупкам билетов на платформе. Начисляется покупателю в ShowCash."
      valueLabel="Процент кэшбэка (0–100)"
      valueKey="cashback_percent"
      load={getCashbackPercent}
      save={setCashbackPercent}
    />
  )
}
