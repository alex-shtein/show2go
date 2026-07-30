/** Модалка выбора тарифа: строки выбираются (радио), описание — по инфо-знаку,
 *  внизу одна кнопка «Купить» для выбранного тарифа. */
import { useState } from 'react'
import { RiInformationLine } from 'react-icons/ri'
import { Modal, ModalCard } from '../../../../shared/ui/Modal'
import { Tooltip } from '../../../../shared/ui/Tooltip'
import { formatTicketPrice } from '../../../../shared/lib/dateUtils'
import { isTierAvailable } from '../../../../entities/event'
import styles from './TierPickerModal.module.css'

export function TierPickerModal({ tiers, onPick, onClose }) {
  // По умолчанию выбран первый доступный (список отсортирован по цене)
  const [selected, setSelected] = useState(() => {
    const i = tiers.findIndex(isTierAvailable)
    return i >= 0 ? i : null
  })
  const [openDesc, setOpenDesc] = useState(null)

  const current = selected !== null ? tiers[selected] : null

  return (
    <Modal onClose={onClose}>
      <ModalCard
        title="Выберите тариф"
        onClose={onClose}
        footer={
          <div className={styles.footer}>
            <div className={styles.footerInfo}>
              {current ? (
                <span className={styles.footerPrice}>{formatTicketPrice(current.price)}</span>
              ) : (
                <span className={styles.footerEmpty}>Нет доступных тарифов</span>
              )}
            </div>
            <button
              type="button"
              className={styles.buy}
              disabled={!current}
              onClick={() => current && onPick(current)}
            >
              Купить
            </button>
          </div>
        }
      >
        <div className={styles.list}>
          {tiers.map((t, i) => {
            const key = t.id ?? i
            const avail = isTierAvailable(t)
            const active = selected === i
            const descOpen = openDesc === key
            const lowLeft = avail && t.total > 0 && t.left / t.total < 0.25
            return (
              <div key={key} className={styles.item}>
                <div
                  role="radio"
                  aria-checked={active}
                  aria-disabled={!avail}
                  tabIndex={avail ? 0 : -1}
                  onClick={() => avail && setSelected(i)}
                  onKeyDown={e => {
                    if (avail && (e.key === 'Enter' || e.key === ' ')) {
                      e.preventDefault()
                      setSelected(i)
                    }
                  }}
                  className={`${styles.row}${active ? ` ${styles.rowActive}` : ''}${avail ? '' : ` ${styles.rowDisabled}`}`}
                >
                  <span className={styles.radio} />
                  <span className={styles.name}>{t.name}</span>
                  {!avail && (
                    <span className={styles.state}>{!t.is_open ? 'Продажи закрыты' : 'Мест нет'}</span>
                  )}
                  <span className={styles.price}>{formatTicketPrice(t.price)}</span>

                  {t.description && (
                    <Tooltip text="Подробнее">
                      <button
                        type="button"
                        className={`${styles.info}${descOpen ? ` ${styles.infoActive}` : ''}`}
                        onClick={e => { e.stopPropagation(); setOpenDesc(descOpen ? null : key) }}
                        aria-label="Описание тарифа"
                        aria-expanded={descOpen}
                      >
                        <RiInformationLine />
                      </button>
                    </Tooltip>
                  )}
                </div>

                {lowLeft && <div className={styles.leftHint}>Осталось {t.left}</div>}

                {t.description && (
                  <div className={`${styles.desc}${descOpen ? ` ${styles.descOpen}` : ''}`}>
                    <div className={styles.descInner}>
                      <div className={styles.descText}>{t.description}</div>
                    </div>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </ModalCard>
    </Modal>
  )
}
