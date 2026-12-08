export interface BookingFormValues {
  customer_name: string
  phone: string
  email: string
  adults: number
}

export type BookingFormErrors = Partial<Record<keyof BookingFormValues, string>>

// the same rules as the backend schema, so the user sees errors before sending
const PHONE = /^\+?[0-9][0-9 ()-]{8,18}[0-9]$/
const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/

export function validateBooking(values: BookingFormValues, seatsLeft: number): BookingFormErrors {
  const errors: BookingFormErrors = {}
  const name = values.customer_name.trim()
  if (name.length < 2) errors.customer_name = 'Укажите имя и фамилию'
  else if (name.length > 120) errors.customer_name = 'Слишком длинное имя'

  if (!PHONE.test(values.phone.trim())) errors.phone = 'Телефон в формате +7 707 000 00 00'
  if (!EMAIL.test(values.email.trim())) errors.email = 'Проверьте адрес почты'

  const maxAdults = Math.min(6, seatsLeft)
  if (!Number.isInteger(values.adults) || values.adults < 1) errors.adults = 'Минимум 1 турист'
  else if (values.adults > maxAdults) errors.adults = `Свободно мест: ${seatsLeft}`
  return errors
}
