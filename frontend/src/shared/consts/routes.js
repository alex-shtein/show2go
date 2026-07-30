/** Константы маршрутов приложения — единственный источник истины для path-строк. */

export const ROUTES = {
  EVENTS: '/events',
  EVENT_DETAIL: (id) => `/events/${id}`,
  EVENT_CREATE: '/events/create',
  EVENT_EDIT: (id) => `/events/my/${id}/edit`,
  SEARCH: '/search',

  PROFILE: '/profile',
  TICKETS: '/tickets',
  FAVORITES: '/favorites',
  MESSAGES: '/messages',

  ORGANIZER: (id) => `/organizers/${id}`,
  ORGANIZER_APPLY: '/organizer/apply',

  AUTH_LOGIN: '/auth/login',
  AUTH_REGISTER: '/auth/register',
  AUTH_VERIFY: '/auth/verify',
  AUTH_FORGOT: '/auth/forgot-password',
  AUTH_RESET: '/auth/reset-password',

  ADMIN_DASHBOARD: '/admin/dashboard',
  ADMIN_ACCOUNTS: '/admin/accounts',
  ADMIN_MODERATION: '/admin/moderation',
  ADMIN_ORGANIZER_REQUESTS: '/admin/organizer-requests',
  ADMIN_ADMINS: '/admin/admins',
  ADMIN_SETTINGS: '/admin/settings',
}
