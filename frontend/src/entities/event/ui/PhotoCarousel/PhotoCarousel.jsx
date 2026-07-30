/** Карусель фотографий события в стиле Cover Flow. */
import { useState, useRef } from 'react'
import { RiHeartLine, RiHeartFill } from 'react-icons/ri'
import { posterGradient } from '../../../../shared/lib/posterGradient'
import styles from './PhotoCarousel.module.css'

function FavButton({ isFav, onFav }) {
  return (
    <button
      onClick={e => { e.stopPropagation(); onFav(e) }}
      style={{
        position: 'absolute',
        top: 8,
        right: 8,
        zIndex: 10,
        background: 'none',
        border: 'none',
        cursor: 'pointer',
        fontSize: 28,
        color: isFav ? '#ff4d6d' : 'rgba(255,255,255,0.85)',
        filter: 'drop-shadow(0 1px 3px rgba(0,0,0,0.6))',
        padding: 0,
        lineHeight: 1,
      }}
    >
      {isFav ? <RiHeartFill /> : <RiHeartLine />}
    </button>
  )
}

export function PhotoCarousel({ urls = [], eventId, title, isFav = false, onFav = null }) {
  const [current, setCurrent] = useState(0)
  const dragStart = useRef(null)
  const isDragging = useRef(false)
  const n = urls.length

  const prev = () => setCurrent(i => (i - 1 + n) % n)
  const next = () => setCurrent(i => (i + 1) % n)

  function getOffset(idx) {
    let off = idx - current
    if (off > n / 2) off -= n
    if (off < -n / 2) off += n
    return off
  }

  function onDragStart(clientX) {
    dragStart.current = clientX
    isDragging.current = true
  }

  function onDragEnd(clientX) {
    if (!isDragging.current || dragStart.current === null) return
    isDragging.current = false
    const dx = clientX - dragStart.current
    dragStart.current = null
    if (Math.abs(dx) < 40) return
    dx < 0 ? next() : prev()
  }

  if (n === 0) {
    return (
      <div className={styles.wrapper}>
        <div style={{ position: 'relative', width: '100%', aspectRatio: '16/9' }}>
          <div className={styles.slide} style={{
            position: 'absolute',
            top: '50%',
            transform: 'translateY(-50%)',
            borderRadius: 12,
            background: posterGradient(eventId ?? title ?? ''),
          }} />
        </div>
      </div>
    )
  }

  if (n === 1) {
    return (
      <div className={styles.wrapper}>
        <div style={{ position: 'relative', width: '100%', aspectRatio: '16/9' }}>
          <div className={styles.slide} style={{
            position: 'absolute',
            top: '50%',
            transform: 'translateY(-50%)',
            borderRadius: 12,
            overflow: 'hidden',
          }}>
            <img
              src={urls[0]}
              alt={title}
              style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }}
            />
            {onFav && <FavButton isFav={isFav} onFav={onFav} />}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className={styles.wrapper}>
      <div
        style={{ position: 'relative', width: '100%', aspectRatio: '16/9', userSelect: 'none' }}
        onMouseDown={e => onDragStart(e.clientX)}
        onMouseUp={e => onDragEnd(e.clientX)}
        onMouseLeave={() => { isDragging.current = false; dragStart.current = null }}
        onTouchStart={e => onDragStart(e.touches[0].clientX)}
        onTouchEnd={e => onDragEnd(e.changedTouches[0].clientX)}
      >
        {urls.map((url, idx) => {
          const off = getOffset(idx)
          if (Math.abs(off) > 2) return null
          const abs = Math.abs(off)
          const scale = 1 - abs * 0.1
          const opacity = abs >= 2 ? 0 : 1 - abs * 0.28

          return (
            <div
              key={idx}
              className={styles.slide}
              onClick={() => { if (off < 0) prev(); else if (off > 0) next() }}
              style={{
                position: 'absolute',
                top: '50%',
                transform: `translateY(-50%) translateX(${off * 95}%) scale(${scale})`,
                opacity,
                zIndex: 5 - abs,
                transition: 'transform 0.38s cubic-bezier(0.25, 0.46, 0.45, 0.94), opacity 0.38s ease',
                borderRadius: 12,
                overflow: 'hidden',
                cursor: off !== 0 ? 'pointer' : 'default',
              }}
            >
              <img
                src={url}
                alt={`фото ${idx + 1}`}
                style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }}
                draggable={false}
              />
              {off === 0 && onFav && <FavButton isFav={isFav} onFav={onFav} />}
            </div>
          )
        })}
      </div>

      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 5, marginTop: 10 }}>
        {urls.map((_, i) => (
          <button
            key={i}
            onClick={() => setCurrent(i)}
            style={{
              width: i === current ? 18 : 6,
              height: 6,
              borderRadius: 3,
              border: 'none',
              padding: 0,
              cursor: 'pointer',
              background: i === current ? 'var(--accent)' : 'var(--text-muted)',
              transition: 'width 0.25s ease, background 0.25s ease',
            }}
          />
        ))}
      </div>
    </div>
  )
}
