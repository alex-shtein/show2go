/** Оверлей модального окна: портал в body (чтобы всегда покрывал весь экран,
 *  включая сайдбар и шапку), закрытие по Esc и клику вне контента. */
import { useEffect, useRef } from 'react'
import { createPortal } from 'react-dom'
import styles from './Modal.module.css'

export function Modal({ onClose, children }) {
  const contentRef = useRef(null)

  useEffect(() => {
    function onKeyDown(e) { if (e.key === 'Escape') onClose() }
    document.addEventListener('keydown', onKeyDown)
    const prevOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', onKeyDown)
      document.body.style.overflow = prevOverflow
    }
  }, [onClose])

  return createPortal(
    <div
      className={styles.overlay}
      onMouseDown={e => { if (!contentRef.current?.contains(e.target)) onClose() }}
    >
      <div ref={contentRef} className={styles.content}>
        {children}
      </div>
    </div>,
    document.body,
  )
}
