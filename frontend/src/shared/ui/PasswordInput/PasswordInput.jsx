import { useState } from 'react'
import { RiEyeLine, RiEyeOffLine } from 'react-icons/ri'
import styles from '../AuthForm/AuthForm.module.css'

export function PasswordInput({ className, ...props }) {
  const [show, setShow] = useState(false)
  return (
    <div className={styles.passwordWrap}>
      <input
        type={show ? 'text' : 'password'}
        className={className}
        {...props}
      />
      <button
        type="button"
        className={styles.passwordToggle}
        onClick={() => setShow(v => !v)}
        tabIndex={-1}
      >
        {show ? <RiEyeOffLine /> : <RiEyeLine />}
      </button>
    </div>
  )
}
