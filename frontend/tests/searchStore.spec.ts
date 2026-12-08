import { createPinia, setActivePinia } from 'pinia'

import { api, ApiError } from '../src/api/client'
import type { SearchResult } from '../src/api/types'
import { useSearchStore } from '../src/stores/search'
import { defaultFilters } from '../src/utils/query'

function result(total: number): SearchResult {
  return { items: [], total, page: 1, page_size: 9 }
}

function deferred<T>() {
  let resolve!: (v: T) => void
  const promise = new Promise<T>((r) => (resolve = r))
  return { promise, resolve }
}

describe('search store', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => vi.restoreAllMocks())

  it('applies only the latest response when requests overlap', async () => {
    const slow = deferred<SearchResult>()
    const fast = deferred<SearchResult>()
    vi.spyOn(api, 'searchTours').mockReturnValueOnce(slow.promise).mockReturnValueOnce(fast.promise)
    const store = useSearchStore()

    const first = store.search({ ...defaultFilters(), country: 'Египет' })
    const second = store.search({ ...defaultFilters(), country: 'Турция' })
    fast.resolve(result(7)) // the newer request answers first
    await second
    slow.resolve(result(99)) // the stale answer arrives late
    await first

    expect(store.total).toBe(7)
    expect(store.filters.country).toBe('Турция')
    expect(store.loading).toBe(false)
  })

  it('shows the server message on error', async () => {
    vi.spyOn(api, 'searchTours').mockRejectedValue(new ApiError(500, 'http_error', 'Сервер недоступен'))
    const store = useSearchStore()

    await store.search(defaultFilters())

    expect(store.error).toBe('Сервер недоступен')
    expect(store.items).toEqual([])
  })
})
