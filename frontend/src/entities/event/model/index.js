/** Доменные константы сущности «событие». */

export const EventStatus = {
  DRAFT: 'draft',
  PENDING: 'pending',
  PUBLISHED: 'published',
  REJECTED: 'rejected',
  CANCELLED: 'cancelled',
}

export const STATUS_LABELS = {
  [EventStatus.DRAFT]: 'Черновик',
  [EventStatus.PENDING]: 'На модерации',
  [EventStatus.PUBLISHED]: 'Опубликовано',
  [EventStatus.REJECTED]: 'Отклонено',
  [EventStatus.CANCELLED]: 'Отменено',
}
