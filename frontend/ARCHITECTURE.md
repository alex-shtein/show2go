# Архитектура фронтенда Show2Go

Методология: **Feature-Sliced Design (FSD)**.
Исходники: `frontend/src/`.

## Правило импортов

```
app → pages → widgets → features → entities → shared
```

Слой импортирует только из слоёв ниже. Между слайсами одного слоя — только через `index.js`.

---

## shared — общий код без бизнес-логики

### `shared/api/`
- **`client.js`** — базовый `apiFetch`: JSON, авто-рефреш по 401, бросает ошибку с сообщением от сервера

### `shared/lib/`
- **`hooks/useInfiniteScroll.js`** — серверная пагинация через IntersectionObserver. Принимает `fetcher({limit, offset})` и массив deps. Возвращает `{ items, loading, loadingMore, error, sentinelRef }`. Сброс при изменении deps.
- **`hooks/useClickOutside.js`** — `useClickOutside(ref, handler)`: вешает `mousedown` на document, вызывает handler при клике вне `ref.current`
- **`dateUtils.js`** — `formatDateTime`, `formatDateTimeShort`, `formatDateShort`, `formatDateNumeric`, `formatTicketPrice`
- **`posterGradient.js`** — `eventPosterStyle(event)`: возвращает CSS-стиль баннера события (фото или градиент по категории)
- **`decodeJwt.js`** — парсинг payload JWT без верификации (для чтения роли/id из токена)

### `shared/config/`
- **`index.js`** — константы: `CATEGORIES`, `AGE_RESTRICTIONS`, `RUSSIAN_CITIES`, `CASHBACK_OPTIONS`

### `shared/consts/`
- **`routes.js`** — константы URL-путей (`ROUTES.events`, `ROUTES.profile` и т.д.)

### `shared/ui/`
| Компонент | Что делает |
|---|---|
| `AuthForm/AuthForm.module.css` | Общие стили всех auth-форм (title, form, group, label, submit, error, passwordWrap…) |
| `CityAutocomplete/` | Поле ввода города с выпадающими подсказками из `RUSSIAN_CITIES` |
| `DatePickerInput/` | Поле даты с выпадающим календарём и выбором времени |
| `EmptyState/` | Заглушка «нет данных»: иконка + заголовок + слот для кнопки |
| `SearchInput/` | Поле поиска с дебаунсом и иконкой лупы |
| `Tabs/` | Таб-навигация: `Tabs({ tabs:[{key,label,icon?,badge?}], value, onChange })` |
| `PasswordInput/` | `<input type="password">` с кнопкой показа/скрытия (глаз) |
| `CollapsibleText/` | Длинный текст с кнопкой «Показать ещё» |
| `Modal/` | Оверлей модального окна: blur-фон, закрытие по Escape и клику вне контента |

---

## entities — бизнес-сущности

Структура каждой сущности: `api/user.js`, `api/admin.js`, `model/`, `ui/`, `index.js`.

### `entities/event/`
**api/user.js** — `getEvents`, `getEvent`, `getMyEvents`, `createEvent`, `updateEvent`, `deleteEvent`, `publishEvent`, `cancelEvent`, `uploadEventPhoto`, `searchEvents`, `getCashbackPercent`, `getFavoriteEvents`, `addToFavorites`, `removeFromFavorites`, `getEventFavoriteIds`, `getEventsByIds`

**api/admin.js** — `getPendingEvents`, `getEventModerationHistory`, `approveModerationEvent`, `rejectModerationEvent`

**model/index.js** — `EventStatus` enum: `draft | published | canceled`

**ui/**
- `EventCard/` — карточка события: постер/градиент, цена, дата, город, кнопка избранного
- `EventStatusBadge/` — бейдж статуса (черновик / на проверке / опубликовано / отклонено / отменено)
- `PhotoCarousel/` — карусель фотографий со стрелками

### `entities/user/`
**api/auth.js** — `login`, `register`, `logout`, `refreshTokens`, `forgotPassword`, `resetPassword`, `verifyEmail`, `resendCode`

**api/user.js** — `getMe`, `updateMe`, `uploadAvatar`

**api/admin.js** — `getAllAccounts`, `banAccount`, `unbanAccount`, `setRole`, `getAdmins`

**model/auth-context.jsx** — `AuthContext`: хранит `account` (payload из JWT), методы `login()`, `logout()`, авто-рефреш токена по 401

**ui/**
- `UserAvatar/` — аватар с инициалами-заглушкой если нет фото
- `RoleBadge/` — бейдж роли (admin / superadmin)

### `entities/organizer/`
**api/user.js** — `getOrganizerById`, `getMyOrganizer`, `updateMyOrganizer`, `createOrganizerRequest`, `getMyOrganizerRequests`

**api/admin.js** — `getOrganizerRequests`, `approveRequest`, `rejectRequest`

**ui/**
- `OrganizerBadge/` — бейдж «Организатор»
- `VerifiedBadge/` — бейдж верификации
- `OrganizerCard/` — карточка профиля организатора

### `entities/ticket/`
**api/user.js** — `getMyTickets`, `purchaseTicket`

**api/admin.js** — `getEventTickets`, `scanTicket`

**ui/**
- `TicketCard/` — карточка билета с flip-анимацией: лицо (событие, дата), обратная сторона (QR-код)

> Ответ `GET /tickets/me` содержит вложенный объект `event` — ticket-service делает batch-запрос к event-service на бэкенде. Фронтенд делает **один запрос** вместо двух.

### `entities/wallet/`
**api/user.js** — `getTransactions`

**api/admin.js** — `getCashbackPercent`, `setCashbackPercent`

**model/index.js** — `TransactionDirection` enum: `credit | debit`

**ui/**
- `BalanceCard/` — карточка баланса (ShowCoin или ShowCash) с суммой и иконкой
- `TransactionItem/` — строка истории транзакции: сумма ± , тип, дата

---

## features — пользовательские сценарии

| Фича | Что делает |
|---|---|
| `auth-by-email/` | Форма входа: email + пароль → `AuthContext.login()` |
| `register/` | Форма регистрации: имя, фамилия, username, email, пол, дата рождения, пароль |
| `verify-email/` | Ввод 6-значного кода из письма + кнопка «Отправить повторно» |
| `reset-password/` | `ForgotPasswordForm` (отправить email) + `ResetPasswordForm` (новый пароль по токену из URL) |
| `edit-profile/` | `EditProfileModal` — Modal с редактированием аватара, полей профиля, данных организатора |
| `add-to-favorites/` | `FavoriteButton` + `FavoritesContext` (Set избранных ID, toggle, синхронизация с сервером) |
| `change-theme/` | `ThemeContext`: light / dark / system, сохранение в localStorage |
| `purchase-ticket/` | `PurchasePanel` — выбор метода оплаты (ShowCoin / ShowCash / смешанный), проверка баланса |
| `top-up-wallet/` | `TopupForm` — выбор суммы пополнения, редирект на YooKassa |
| `apply-as-organizer/` | `ApplyOrganizerFlow` — многошаговый флоу: статус заявки → соглашение → форма |
| `scan-ticket/` | `QrScannerModal` — Modal с HTML5 QR-камерой, результат с данными покупателя |
| `moderate-event/` | `ModerationControls` — кнопки «Одобрить» / «Отклонить» с формой причины (admin) |
| `manage-account/` | `AccountActions` — кнопки «Забанить» / «Разбанить» (admin) |
| `manage-cashback/` | `CashbackForm` — изменение процента кэшбека (admin) |

---

## widgets — самостоятельные блоки страниц

| Виджет | Что делает |
|---|---|
| `header/` | `MainHeader` (лого, навигация, аватар) + `WalletWidget` (баланс-пилюля + дропдаун) + `SettingsModal` |
| `sidebar/` | Боковая навигация с иконками, коллапс на мобильных; `SidebarContext` управляет open/close |
| `events-catalog/` | `EventsCatalog` (бесконечная прокрутка EventCard) + `FiltersPanel` (поиск, город, категория, дата) |
| `event-detail/` | Полный экран события: карусель фото, описание, `PurchasePanel`, статус, организатор |
| `event-editor-form/` | Форма создания/редактирования события: все поля + загрузка фото + live-превью |
| `my-events/` | Сетка событий организатора с бесконечной прокруткой, статусами, кнопкой QR-сканера |
| `profile-overview/` | Страница профиля: баннер, аватар, бейджи, табы «Мои события» / «Избранное» / «О себе» |
| `organizer-profile/` | Публичный профиль организатора: данные бренда, список событий |
| `tickets-list/` | Сетка `TicketCard` с бесконечной прокруткой, сортировка (активные → использованные) |
| `favorites-list/` | Сетка избранных `EventCard` с бесконечной прокруткой |
| `wallet-overview/` | `BalanceCard` × 2 (ShowCoin + ShowCash) + `TopupForm` + история `TransactionItem` |
| `dashboard-stats/` | Статистика платформы: StatCard-и с аналитикой + BreakdownBar (admin) |
| `moderation-queue/` | Табы «На рассмотрении» / «История», по 20 штук, карточки с diff-ом изменений + `ModerationControls` |
| `accounts-table/` | Таблица аккаунтов с поиском и бесконечной прокруткой, `AccountActions` в каждой строке |
| `organizer-requests-list/` | Табы «На рассмотрении» / «Подтверждённые» / «Отклонённые», бесконечная прокрутка, одобрить/отклонить |

---

## pages — маршруты

Страницы — тонкие обёртки. Сами не содержат логики — только компонуют виджеты и Header.

### Публичные и авторизованные (`Layout` — с сайдбаром)

| URL | Страница | Виджеты на странице |
|---|---|---|
| `/events` | `EventsCatalogPage` | `Header` + `EventsCatalog` + `FiltersPanel` (внутри EventsCatalog) |
| `/events/:id` | `EventDetailPage` | `EventDetail` (Header встроен внутрь виджета) |
| `/events/create` | `EventEditorPage` | `Header` + `EventEditorForm` |
| `/events/my/:id/edit` | `EventEditorPage` | `Header` + `EventEditorForm` (тот же компонент, загружает данные по id) |
| `/organizers/:id` | `OrganizerProfilePage` | `Header` + `OrganizerProfile` |
| `/profile` | `ProfilePage` | `Header` + `ProfileOverview` |
| `/tickets` | `TicketsPage` | `Header` + `TicketsList` |
| `/favorites` | `FavoritesPage` | `Header` + `FavoritesList` |
| `/wallet` | `WalletPage` | `Header` + `WalletOverview` |
| `/messages` | `MessagesPage` | `Header` + заглушка «скоро» |
| `/organizer/apply` | `OrganizerApplyPage` | `ApplyOrganizerFlow` |

### Auth-страницы (`AuthLayout` — без сайдбара, двух-колоночный вид)

Все auth-страницы используют `pages/auth/AuthLayout.jsx` — форма слева, иллюстрация справа.

| URL | Страница | Форма |
|---|---|---|
| `/auth/login` | `LoginPage` | `LoginForm` |
| `/auth/register` | `RegisterPage` | `RegisterForm` |
| `/auth/verify` | `VerifyPage` | `VerifyForm` |
| `/auth/forgot-password` | `ForgotPasswordPage` | `ForgotPasswordForm` |
| `/auth/reset-password` | `ResetPasswordPage` | `ResetPasswordForm` |

Если пользователь уже авторизован — `/auth/login`, `/auth/register`, `/auth/verify` редиректят на `/events`.

### Admin-страницы (`AdminLayout` — отдельный layout, lazy-загрузка)

Доступны только для ролей `admin` и `superadmin`. Грузятся через `React.lazy` — не попадают в основной бандл.

| URL | Страница | Виджет |
|---|---|---|
| `/admin/dashboard` | `AdminDashboardPage` | `Header(admin)` + `DashboardStats` |
| `/admin/accounts` | `AdminAccountsPage` | `Header(admin)` + `AccountsTable` |
| `/admin/moderation` | `AdminModerationPage` | `Header(admin)` + `ModerationQueue` |
| `/admin/organizer-requests` | `AdminOrganizerRequestsPage` | `Header(admin)` + `OrganizerRequestsList` |
| `/admin/admins` | `AdminAdminsPage` | `Header(admin)` + таблица админов + `PromoteSearch` |
| `/admin/settings` | `AdminSettingsPage` | `Header(admin)` + `CashbackForm` |

---

## app — инициализация

| Файл | Что делает |
|---|---|
| `main.jsx` | Точка входа: `ReactDOM.createRoot` |
| `providers.jsx` | Все провайдеры контекстов: `Theme`, `Auth`, `Favorites`, `Sidebar` |
| `router.jsx` | Все маршруты React Router с группировкой по layout |
| `BannedOverlay.jsx` | Оверлей «аккаунт заблокирован» поверх всего (читает `AuthContext.isBanned`) |
| `layouts/Layout.jsx` | Layout пользовательских страниц: `Sidebar` + `<Outlet />` |
| `layouts/AdminLayout.jsx` | Layout admin-страниц: admin sidebar + `<Outlet />` |
| `layouts/AuthLayout.jsx` | Layout auth-страниц: просто `<Outlet />` без сайдбара |
| `layouts/ProtectedRoute.jsx` | Редирект неавторизованных → `/auth/login`; не-admin → `/events` |

---

