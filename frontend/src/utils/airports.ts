// IATA codes of the airports a traveller actually flies through.
// Resorts without their own airport use the nearest one.
const AIRPORTS: Record<string, string> = {
  Алматы: 'ALA',
  Астана: 'NQZ',
  Анталья: 'AYT',
  Кемер: 'AYT',
  Аланья: 'GZP',
  'Шарм-эль-Шейх': 'SSH',
  Хургада: 'HRG',
  Дубай: 'DXB',
  'Рас-эль-Хайма': 'RKT',
  Пхукет: 'HKT',
  Паттайя: 'UTP',
  Нячанг: 'CXR',
  Батуми: 'BUS',
  'Атолл Мале': 'MLE',
}

/** Airport code for a city, or the first three letters if the city is unknown. */
export function airportCode(city: string): string {
  return AIRPORTS[city] ?? city.slice(0, 3).toUpperCase()
}
