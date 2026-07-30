/** Кастомная подсказка при наведении.
 *  Рендерится через портал в body и позиционируется по координатам триггера —
 *  поэтому не зависит от overflow/position родителя (карточки, модалки, тулбары)
 *  и не добавляет лишнюю обёртку (handlers вешаются прямо на дочерний элемент). */
import { useState, useRef, cloneElement } from 'react'
import { createPortal } from 'react-dom'
import styles from './Tooltip.module.css'

const DELAY = 350

export function Tooltip({ text, children }) {
  const [pos, setPos] = useState(null)
  const timerRef = useRef(null)

  function show(e) {
    const el = e.currentTarget
    clearTimeout(timerRef.current)
    timerRef.current = setTimeout(() => {
      const r = el.getBoundingClientRect()
      setPos({ left: r.left + r.width / 2, top: r.bottom + 8 })
    }, DELAY)
  }

  function hide() {
    clearTimeout(timerRef.current)
    setPos(null)
  }

  const trigger = cloneElement(children, {
    onMouseEnter: (e) => { show(e); children.props.onMouseEnter?.(e) },
    onMouseLeave: (e) => { hide(); children.props.onMouseLeave?.(e) },
    onClick: (e) => { hide(); children.props.onClick?.(e) },
  })

  return (
    <>
      {trigger}
      {pos && createPortal(
        <span className={styles.tip} style={{ left: pos.left, top: pos.top }} role="tooltip">
          {text}
        </span>,
        document.body,
      )}
    </>
  )
}
