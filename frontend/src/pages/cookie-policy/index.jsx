import { useNavigate } from 'react-router-dom'
import { RiArrowLeftLine } from 'react-icons/ri'
import styles from './CookiePolicyPage.module.css'

export function CookiePolicyPage() {
  const navigate = useNavigate()

  return (
    <div className={styles.outer}>
      <div className={styles.doc}>
        <button className={styles.back} onClick={() => navigate(-1)}>
          <RiArrowLeftLine /> Вернуться назад
        </button>

        <div className={styles.docHeader}>
          <h1 className={styles.title}>Согласие на обработку файлов cookie</h1>
        </div>

        <div className={styles.content}>
          <p>
            Платформа использует файлы cookie (небольшие текстовые файлы, сохраняемые
            на устройстве Пользователя) и аналогичные технологии (веб-маяки, пиксели,
            скрипты аналитики) для:
          </p>

          <ul>
            <li>обеспечения работоспособности Платформы (сессионные cookie);</li>
            <li>аутентификации и безопасности (защита от подбора паролей, обнаружение взломов);</li>
            <li>запоминания предпочтений Пользователя (язык, регион);</li>
            <li>
              сбора обезличенной аналитической информации о посещаемости и использовании
              Платформы (Яндекс.Метрика или аналоги);
            </li>
            <li>показа релевантных рекламных объявлений (при наличии рекламных модулей).</li>
          </ul>

          <p>
            Продолжая использовать Платформу, Пользователь соглашается с использованием
            файлов cookie. Пользователь может изменить настройки браузера для блокировки
            или удаления cookie, однако это может привести к ограничению функциональности
            Платформы.
          </p>
        </div>
      </div>
    </div>
  )
}
