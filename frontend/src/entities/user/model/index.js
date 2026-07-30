/** Доменные константы сущности «пользователь». */

export const Role = {
  USER: 'user',
  ADMIN: 'admin',
  SUPERADMIN: 'superadmin',
}

export const ROLE_LABELS = {
  [Role.USER]: 'Пользователь',
  [Role.ADMIN]: 'Администратор',
  [Role.SUPERADMIN]: 'Суперадмин',
}
