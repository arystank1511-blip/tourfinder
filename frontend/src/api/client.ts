import type { Booking, BookingCreate, Departure, FakeCheckout, Payment, SearchResult } from './types'

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let res: Response
  try {
    res = await fetch(`/api${path}`, {
      ...init,
      headers: { 'Content-Type': 'application/json', ...init.headers },
    })
  } catch {
    throw new ApiError(0, 'network_error', 'Нет связи с сервером. Проверьте интернет и попробуйте ещё раз')
  }

  if (!res.ok) {
    let code = 'http_error'
    let message = `Ошибка сервера (${res.status})`
    try {
      const body = await res.json()
      if (body?.error) {
        code = body.error.code
        message = body.error.message
      } else if (res.status === 422) {
        code = 'validation_error'
        message = 'Проверьте введённые данные'
      }
    } catch {
      // body is not JSON: keep the generic message
    }
    throw new ApiError(res.status, code, message)
  }
  return (await res.json()) as T
}

export type QueryParams = Record<string, string | number>

function withQuery(path: string, params: QueryParams): string {
  const qs = new URLSearchParams(Object.entries(params).map(([k, v]) => [k, String(v)])).toString()
  return qs ? `${path}?${qs}` : path
}

export const api = {
  searchTours: (params: QueryParams) => request<SearchResult>(withQuery('/tours/search', params)),
  countries: () => request<string[]>('/tours/countries'),
  departureCities: () => request<string[]>('/tours/departure-cities'),
  departure: (id: number) => request<Departure>(`/departures/${id}`),

  createBooking: (data: BookingCreate, idempotencyKey: string) =>
    request<Booking>('/bookings', {
      method: 'POST',
      body: JSON.stringify(data),
      headers: { 'Idempotency-Key': idempotencyKey },
    }),
  booking: (id: string) => request<Booking>(`/bookings/${id}`),
  cancelBooking: (id: string) => request<Booking>(`/bookings/${id}/cancel`, { method: 'POST' }),
  startPayment: (bookingId: string) => request<Payment>(`/bookings/${bookingId}/payments`, { method: 'POST' }),

  fakeCheckout: (ref: string) => request<FakeCheckout>(`/fake-provider/payments/${ref}`),
  fakeComplete: (ref: string, result: 'succeeded' | 'failed') =>
    request<FakeCheckout>(`/fake-provider/payments/${ref}/complete`, {
      method: 'POST',
      body: JSON.stringify({ result }),
    }),
}
