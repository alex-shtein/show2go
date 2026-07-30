/** Доменные константы сущности «билет». */

export const TicketStatus = {
  ACTIVE: 'active',
  USED: 'used',
  CANCELLED: 'cancelled',
}

export const TICKET_STATUS_LABELS = {
  [TicketStatus.ACTIVE]: 'Активен',
  [TicketStatus.USED]: 'Использован',
  [TicketStatus.CANCELLED]: 'Отменено',
}
