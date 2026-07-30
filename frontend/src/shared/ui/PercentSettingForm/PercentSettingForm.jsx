/** Форма настройки процента (0–100) — общая для кэшбэка и комиссии (superadmin).
 *  Логика: загрузка текущего значения, dirty-состояние, валидация, сохранение. */
import { useState, useEffect } from 'react'
import { Skeleton } from '../Skeleton'
import styles from './PercentSettingForm.module.css'

/**
 * @param {{
 *   title: string, description: string, valueLabel: string,
 *   valueKey: string,                       // ключ значения в ответе load()
 *   load: () => Promise<object>,            // возвращает объект с процентом
 *   save: (percent: number) => Promise<void>,
 *   min?: number, max?: number,
 * }} props
 */
export function PercentSettingForm({ title, description, valueLabel, valueKey, load, save, min = 0, max = 100 }) {
  const [saved, setSaved] = useState('')
  const [value, setValue] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    load()
      .then(data => {
        const v = String(data[valueKey])
        setValue(v)
        setSaved(v)
      })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [load, valueKey])

  const isDirty = value !== saved

  async function handleSave(e) {
    e.preventDefault()
    if (!isDirty) return
    setError(null)
    const percent = Number(value)
    if (isNaN(percent) || percent < min || percent > max) {
      setError(`Введите значение от ${min} до ${max}`)
      return
    }
    setSaving(true)
    try {
      await save(percent)
      setSaved(value)
    } catch (e) {
      setError(e.message)
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <PercentSettingFormSkeleton />

  return (
    <div className={styles.card}>
      <div className={styles.cardTitle}>{title}</div>
      <p className={styles.cardDesc}>{description}</p>
      <form onSubmit={handleSave} className={styles.form}>
        <label className={styles.label}>
          {valueLabel}
          <input
            className={styles.input}
            type="number"
            min={min}
            max={max}
            value={value}
            onChange={e => { setValue(e.target.value); setError(null) }}
          />
        </label>
        {error && <div className={styles.error}>{error}</div>}
        <div className={styles.footer}>
          <button type="submit" disabled={!isDirty || saving} className={styles.saveBtn}>
            {saving ? 'Сохранение…' : 'Сохранить'}
          </button>
        </div>
      </form>
    </div>
  )
}

export function PercentSettingFormSkeleton() {
  return (
    <div className={styles.card}>
      <Skeleton width="45%" height={18} radius={6} />
      <Skeleton width="100%" height={12} radius={6} />
      <Skeleton width="72%" height={12} radius={6} />
      <div className={styles.form}>
        <div className={styles.label}>
          <Skeleton width="55%" height={13} radius={6} />
          <Skeleton width="100%" height={40} radius={8} />
        </div>
        <div className={styles.footer}>
          <Skeleton width={120} height={40} radius={8} />
        </div>
      </div>
    </div>
  )
}
