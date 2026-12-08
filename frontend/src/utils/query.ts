import type { LocationQuery } from 'vue-router'

import type { QueryParams } from '../api/client'
import type { SearchFilters, SortOrder } from '../api/types'

export function defaultFilters(): SearchFilters {
  return {
    country: '',
    departure_city: '',
    date_from: '',
    date_to: '',
    nights_min: null,
    nights_max: null,
    adults: 2,
    price_max: null,
    sort: 'price_asc',
    page: 1,
  }
}

const SORTS: SortOrder[] = ['price_asc', 'price_desc', 'date']
const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/

function first(value: LocationQuery[string] | undefined): string {
  const v = Array.isArray(value) ? value[0] : value
  return typeof v === 'string' ? v.trim() : ''
}

function intInRange(value: string, min: number, max: number): number | null {
  if (!/^\d+$/.test(value)) return null
  const n = Number(value)
  return n >= min && n <= max ? n : null
}

/** Read filters from the URL. Anything invalid falls back to the default. */
export function queryToFilters(query: LocationQuery): SearchFilters {
  const f = defaultFilters()
  f.country = first(query.country)
  f.departure_city = first(query.from)
  const dateFrom = first(query.date_from)
  const dateTo = first(query.date_to)
  f.date_from = ISO_DATE.test(dateFrom) ? dateFrom : ''
  f.date_to = ISO_DATE.test(dateTo) ? dateTo : ''
  f.nights_min = intInRange(first(query.nights_min), 1, 30)
  f.nights_max = intInRange(first(query.nights_max), 1, 30)
  f.adults = intInRange(first(query.adults), 1, 6) ?? 2
  f.price_max = intInRange(first(query.price_max), 0, 100_000_000)
  const sort = first(query.sort) as SortOrder
  f.sort = SORTS.includes(sort) ? sort : 'price_asc'
  f.page = intInRange(first(query.page), 1, 10_000) ?? 1
  return f
}

function isNum(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value)
}

/** Only non-default values go to the URL, so links stay short and shareable. */
export function filtersToQuery(f: SearchFilters): Record<string, string> {
  const d = defaultFilters()
  const q: Record<string, string> = {}
  if (f.country) q.country = f.country
  if (f.departure_city) q.from = f.departure_city
  if (f.date_from) q.date_from = f.date_from
  if (f.date_to) q.date_to = f.date_to
  // v-model.number gives "" for a cleared input, so check for a real number
  if (isNum(f.nights_min) && f.nights_min > 0) q.nights_min = String(f.nights_min)
  if (isNum(f.nights_max) && f.nights_max > 0) q.nights_max = String(f.nights_max)
  if (f.adults !== d.adults) q.adults = String(f.adults)
  if (isNum(f.price_max) && f.price_max >= 0) q.price_max = String(f.price_max)
  if (f.sort !== d.sort) q.sort = f.sort
  if (f.page !== 1) q.page = String(f.page)
  return q
}

export const PAGE_SIZE = 9

export function filtersToApiParams(f: SearchFilters): QueryParams {
  const { from, ...rest } = filtersToQuery(f)
  return {
    ...rest,
    ...(from ? { departure_city: from } : {}),
    adults: f.adults,
    page: f.page,
    page_size: PAGE_SIZE,
  }
}
