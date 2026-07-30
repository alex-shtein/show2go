/** Кнопка добавления/удаления события из избранного. */
import { useNavigate } from 'react-router-dom'
import { RiHeartLine, RiHeartFill } from 'react-icons/ri'
import { useAuth } from '../../../../entities/user/model/auth-context'
import { useFavorites } from '../../model/favorites-context'
import styles from './FavoriteButton.module.css'

export function FavoriteButton({ eventId, className }) {
  const { account } = useAuth()
  const { favoriteIds, toggle } = useFavorites()
  const navigate = useNavigate()

  const isFav = favoriteIds.has(eventId)

  function handleClick(e) {
    e.stopPropagation()
    if (!account) {
      navigate(`/auth/login?returnTo=/events/${eventId}`)
      return
    }
    toggle(eventId)
  }

  return (
    <button
      className={`${styles.btn}${isFav ? ` ${styles.active}` : ''} ${className ?? ''}`}
      onClick={handleClick}
    >
      {isFav ? <RiHeartFill /> : <RiHeartLine />}
    </button>
  )
}
