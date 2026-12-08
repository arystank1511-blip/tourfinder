import { formatCountdown, formatPrice, pluralNights } from '../src/utils/format'

describe('format', () => {
  it('formats tenge with thousand separators', () => {
    expect(formatPrice(1250000).replace(/\s/g, ' ')).toBe('1 250 000 ₸')
  })

  it.each([
    [1, '1 ночь'],
    [3, '3 ночи'],
    [5, '5 ночей'],
    [11, '11 ночей'],
    [12, '12 ночей'],
    [21, '21 ночь'],
    [22, '22 ночи'],
  ])('pluralizes %i nights', (n, expected) => {
    expect(pluralNights(n)).toBe(expected)
  })

  it('formats the countdown and never goes negative', () => {
    expect(formatCountdown(125_000)).toBe('2:05')
    expect(formatCountdown(-5_000)).toBe('0:00')
  })
})
