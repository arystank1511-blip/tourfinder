import type { BookingStatus, MealPlan } from '../api/types'

const money = new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 0 })

export function formatPrice(value: number): string {
  return `${money.format(value)} ₸`
}

export function formatDate(isoDate: string): string {
  // a plain date ("2027-03-14") must not shift by timezone
  const [y, m, d] = isoDate.split('-').map(Number)
  return new Date(y ?? 0, (m ?? 1) - 1, d ?? 1).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' })
}

export function pluralNights(n: number): string {
  const mod10 = n % 10
  const mod100 = n % 100
  if (mod10 === 1 && mod100 !== 11) return `${n} ночь`
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return `${n} ночи`
  return `${n} ночей`
}

const GROUP = ['', 'за одного', 'за двоих', 'за троих', 'за четверых', 'за пятерых', 'за шестерых']

/** "за двоих" — how people say who the price is for */
export function forGroup(adults: number): string {
  return GROUP[adults] ?? `за ${adults} чел.`
}

export function formatDay(isoDate: string): { day: string; month: string; weekday: string } {
  const [y, m, d] = isoDate.split('-').map(Number)
  const date = new Date(y ?? 0, (m ?? 1) - 1, d ?? 1)
  return {
    day: String(date.getDate()),
    month: date.toLocaleDateString('ru-RU', { month: 'short' }).replace('.', ''),
    weekday: date.toLocaleDateString('ru-RU', { weekday: 'short' }),
  }
}

export const MEAL_LABELS: Record<MealPlan, string> = {
  RO: 'Без питания',
  BB: 'Завтраки',
  HB: 'Завтрак и ужин',
  AI: 'Всё включено',
}

export const STATUS_LABELS: Record<BookingStatus, string> = {
  pending_payment: 'Ожидает оплаты',
  paid: 'Оплачено',
  cancelled: 'Отменено',
  expired: 'Бронь истекла',
}

export function formatCountdown(ms: number): string {
  const total = Math.max(0, Math.floor(ms / 1000))
  const min = Math.floor(total / 60)
  const sec = total % 60
  return `${min}:${String(sec).padStart(2, '0')}`
}
