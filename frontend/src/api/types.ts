export type MealPlan = 'RO' | 'BB' | 'HB' | 'AI'
export type BookingStatus = 'pending_payment' | 'paid' | 'cancelled' | 'expired'
export type PaymentStatus = 'pending' | 'succeeded' | 'failed' | 'refund_required'
export type SortOrder = 'price_asc' | 'price_desc' | 'date'

export interface Tour {
  id: number
  title: string
  country: string
  city: string
  hotel: string
  stars: number
  meal: MealPlan
  description: string
}

export interface Departure {
  id: number
  start_date: string
  nights: number
  departure_city: string
  price_per_adult: number
  seats_left: number
  tour: Tour
}

export interface SearchResult {
  items: Departure[]
  total: number
  page: number
  page_size: number
}

export interface SearchFilters {
  country: string
  departure_city: string
  date_from: string
  date_to: string
  nights_min: number | null
  nights_max: number | null
  adults: number
  price_max: number | null
  sort: SortOrder
  page: number
}

export interface BookingCreate {
  departure_id: number
  adults: number
  customer_name: string
  phone: string
  email: string
}

export interface Booking {
  id: string
  status: BookingStatus
  adults: number
  total_price: number
  customer_name: string
  phone: string
  email: string
  created_at: string
  expires_at: string
  departure: Departure
}

export interface Payment {
  id: string
  booking_id: string
  provider_ref: string
  amount: number
  status: PaymentStatus
  checkout_url: string
}

export interface FakeCheckout {
  provider_ref: string
  amount: number
  status: PaymentStatus
  booking_id: string
}
