/** Кнопки бан/разбан аккаунта. */
import { useState, useRef } from 'react'
import { RiLockLine, RiLockUnlockLine } from 'react-icons/ri'
import { banAccount, unbanAccount } from '../../../../entities/user/api/admin'
import styles from './AccountActions.module.css'

export function AccountActions({ account, onUpdated }) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const inFlightRef = useRef(false)

  async function handleToggleBan(e) {
    e.stopPropagation()
    if (inFlightRef.current) return
    inFlightRef.current = true
    setLoading(true)
    setError(null)
    try {
      if (account.is_banned) {
        await unbanAccount(account.id)
      } else {
        await banAccount(account.id)
      }
      onUpdated?.()
    } catch (err) {
      setError(err.message)
      setLoading(false)
      inFlightRef.current = false
    }
  }

  return (
    <>
      {error && <div className={styles.rowError}>{error}</div>}
      <button
        className={styles.actionBtn}
        onClick={handleToggleBan}
        disabled={loading}
      >
        {loading
          ? '…'
          : account.is_banned
            ? <><RiLockUnlockLine /> Разбанить</>
            : <><RiLockLine /> Забанить</>
        }
      </button>
    </>
  )
}
