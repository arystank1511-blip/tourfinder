import { defineStore } from 'pinia'
import { ref } from 'vue'

import { api, ApiError } from '../api/client'
import type { Departure, SearchFilters } from '../api/types'
import { defaultFilters, filtersToApiParams, PAGE_SIZE } from '../utils/query'

export const useSearchStore = defineStore('search', () => {
  const filters = ref<SearchFilters>(defaultFilters())
  const items = ref<Departure[]>([])
  const total = ref(0)
  const loading = ref(false)
  const error = ref<string | null>(null)
  const countries = ref<string[]>([])
  const cities = ref<string[]>([])

  // Every search gets a number. If the user changes filters quickly, an older
  // response can arrive after a newer one; only the latest one is applied.
  let lastRequest = 0

  async function search(next: SearchFilters): Promise<void> {
    filters.value = { ...next }
    const requestId = ++lastRequest
    loading.value = true
    error.value = null
    try {
      const result = await api.searchTours(filtersToApiParams(next))
      if (requestId !== lastRequest) return
      items.value = result.items
      total.value = result.total
    } catch (e) {
      if (requestId !== lastRequest) return
      items.value = []
      total.value = 0
      error.value = e instanceof ApiError ? e.message : 'Не удалось загрузить туры'
    } finally {
      if (requestId === lastRequest) loading.value = false
    }
  }

  async function loadOptions(): Promise<void> {
    if (countries.value.length) return
    // the search works without these lists, so a failure here is not shown
    const [c, d] = await Promise.allSettled([api.countries(), api.departureCities()])
    if (c.status === 'fulfilled') countries.value = c.value
    if (d.status === 'fulfilled') cities.value = d.value
  }

  const pageCount = () => Math.max(1, Math.ceil(total.value / PAGE_SIZE))

  return { filters, items, total, loading, error, countries, cities, search, loadOptions, pageCount }
})
