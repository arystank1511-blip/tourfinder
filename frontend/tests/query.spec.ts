import { defaultFilters, filtersToApiParams, filtersToQuery, queryToFilters } from '../src/utils/query'

describe('URL <-> filters', () => {
  it('round-trips non-default filters', () => {
    const f = { ...defaultFilters(), country: 'Турция', date_from: '2027-03-10', adults: 3, price_max: 500000, page: 2 }
    expect(queryToFilters(filtersToQuery(f))).toEqual(f)
  })

  it('keeps the URL short for default filters', () => {
    expect(filtersToQuery(defaultFilters())).toEqual({})
  })

  it('drops invalid values instead of sending them to the API', () => {
    const f = queryToFilters({ adults: '99', nights_min: 'abc', date_from: '10.03.2027', sort: 'hack', page: '-1' })
    expect(f.adults).toBe(2)
    expect(f.nights_min).toBeNull()
    expect(f.date_from).toBe('')
    expect(f.sort).toBe('price_asc')
    expect(f.page).toBe(1)
  })

  it('ignores cleared number inputs (v-model.number gives "")', () => {
    const f = { ...defaultFilters(), price_max: '' as unknown as number, nights_min: '' as unknown as number }
    expect(filtersToQuery(f)).toEqual({})
  })

  it('always sends adults, page and page_size to the API', () => {
    expect(filtersToApiParams(defaultFilters())).toEqual({ adults: 2, page: 1, page_size: 9 })
  })
})
