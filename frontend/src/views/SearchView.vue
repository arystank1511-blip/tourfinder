<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import type { SearchFilters, SortOrder } from '../api/types'
import AppHeader from '../components/AppHeader.vue'
import SearchForm from '../components/SearchForm.vue'
import TicketCard from '../components/TicketCard.vue'
import { useSearchStore } from '../stores/search'
import { filtersToQuery, queryToFilters } from '../utils/query'

const route = useRoute()
const router = useRouter()
const store = useSearchStore()
const { filters, items, total, loading, error, countries, cities } = storeToRefs(store)

onMounted(() => store.loadOptions())

// The URL is the single source of truth: back/forward and shared links just work.
watch(
  () => route.query,
  (query) => store.search(queryToFilters(query)),
  { immediate: true },
)

function apply(next: SearchFilters) {
  router.push({ query: filtersToQuery(next) })
}

const SORTS: { value: SortOrder; label: string }[] = [
  { value: 'price_asc', label: 'Дешевле' },
  { value: 'date', label: 'Раньше вылет' },
  { value: 'price_desc', label: 'Дороже' },
]

const priceCap = ref<number | ''>(filters.value.price_max ?? '')
watch(
  () => filters.value.price_max,
  (v) => (priceCap.value = v ?? ''),
)
function applyPrice() {
  const value = typeof priceCap.value === 'number' && priceCap.value > 0 ? priceCap.value : null
  if (value !== filters.value.price_max) apply({ ...filters.value, price_max: value, page: 1 })
}

function goToPage(page: number) {
  apply({ ...filters.value, page })
  window.scrollTo({ top: 0 })
}

function plural(n: number): string {
  const m10 = n % 10
  const m100 = n % 100
  if (m10 === 1 && m100 !== 11) return 'тур'
  if (m10 >= 2 && m10 <= 4 && (m100 < 12 || m100 > 14)) return 'тура'
  return 'туров'
}
</script>

<template>
  <div class="band">
    <AppHeader />
    <div class="wrap">
      <SearchForm :filters="filters" :countries="countries" :cities="cities" :loading="loading" @submit="apply" />
    </div>
  </div>

  <main class="wrap">
    <div class="toolbar">
      <p class="count" aria-live="polite" data-test="total">
        <template v-if="loading && !items.length">Ищем туры…</template>
        <template v-else-if="!error">{{ total }} {{ plural(total) }}</template>
      </p>
      <div class="controls">
        <div class="segmented" role="group" aria-label="Сортировка">
          <button
            v-for="s in SORTS"
            :key="s.value"
            type="button"
            :aria-pressed="filters.sort === s.value"
            @click="apply({ ...filters, sort: s.value, page: 1 })"
          >
            {{ s.label }}
          </button>
        </div>
        <label class="price-cap">
          До
          <input
            v-model.number="priceCap"
            type="number"
            min="0"
            step="50000"
            inputmode="numeric"
            placeholder="любой цены"
            @change="applyPrice"
            @keydown.enter.prevent="applyPrice"
          />
          ₸ на человека
        </label>
      </div>
    </div>

    <div v-if="error" class="notice is-error" role="alert">
      <h2>Туры не загрузились</h2>
      <p>{{ error }}</p>
      <button class="btn" @click="store.search(filters)">Повторить поиск</button>
    </div>

    <div v-else-if="loading && !items.length" class="tickets" aria-hidden="true">
      <div v-for="n in 4" :key="n" class="ticket skeleton" />
    </div>

    <div v-else-if="!items.length" class="notice">
      <h2>Под эти условия туров нет</h2>
      <p>Расширьте даты, уберите ограничение по цене или выберите другую страну.</p>
      <button class="btn" @click="apply({ ...filters, country: '', date_from: '', date_to: '', nights_min: null, nights_max: null, price_max: null, page: 1 })">
        Показать все туры
      </button>
    </div>

    <template v-else>
      <div class="tickets" :class="{ 'is-stale': loading }">
        <TicketCard v-for="d in items" :key="d.id" :departure="d" :adults="filters.adults" />
      </div>
      <nav v-if="store.pageCount() > 1" class="pager" aria-label="Страницы результатов">
        <button class="btn" :disabled="filters.page <= 1" @click="goToPage(filters.page - 1)">Назад</button>
        <span class="muted">Страница {{ filters.page }} из {{ store.pageCount() }}</span>
        <button class="btn" :disabled="filters.page >= store.pageCount()" @click="goToPage(filters.page + 1)">
          Дальше
        </button>
      </nav>
      <div v-else class="pager" />
    </template>
  </main>
</template>
