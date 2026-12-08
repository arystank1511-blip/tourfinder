<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import type { SearchFilters } from '../api/types'
import DateSlot from './DateSlot.vue'

const props = defineProps<{ filters: SearchFilters; countries: string[]; cities: string[]; loading: boolean }>()
const emit = defineEmits<{ submit: [filters: SearchFilters] }>()

// local draft: results change only when the person presses the button
const draft = ref<SearchFilters>({ ...props.filters })
watch(
  () => props.filters,
  (value) => (draft.value = { ...value }),
)

const error = ref('')
const today = new Date().toISOString().slice(0, 10)
const hasFilters = computed(() =>
  Boolean(
    props.filters.country ||
      props.filters.departure_city ||
      props.filters.date_from ||
      props.filters.date_to ||
      props.filters.nights_min ||
      props.filters.nights_max,
  ),
)

function submit() {
  const f = draft.value
  if (f.date_from && f.date_to && f.date_to < f.date_from) {
    error.value = 'Вторая дата раньше первой. Поменяйте их местами.'
    return
  }
  if (f.nights_min && f.nights_max && f.nights_max < f.nights_min) {
    error.value = 'Максимум ночей меньше минимума.'
    return
  }
  error.value = ''
  emit('submit', { ...f, page: 1 })
}

function reset() {
  error.value = ''
  emit('submit', { ...draft.value, country: '', departure_city: '', date_from: '', date_to: '', nights_min: null, nights_max: null, page: 1 })
}
</script>

<template>
  <form class="finder" @submit.prevent="submit" novalidate>
    <h1 class="finder-title">Туры из Алматы и Астаны</h1>
    <p class="finder-lead">Перелёт, отель и трансфер одной бронью. Места держим 15 минут, пока вы оплачиваете.</p>

    <div class="searchbar">
      <div class="sb-cell">
        <label class="sb-label" for="f-from">Откуда вылет</label>
        <select id="f-from" v-model="draft.departure_city" class="sb-input">
          <option value="">Любой город</option>
          <option v-for="c in cities" :key="c" :value="c">{{ c }}</option>
        </select>
      </div>
      <div class="sb-cell">
        <label class="sb-label" for="f-country">Куда поедем</label>
        <select id="f-country" v-model="draft.country" class="sb-input" data-test="country">
          <option value="">Любая страна</option>
          <option v-for="c in countries" :key="c" :value="c">{{ c }}</option>
        </select>
      </div>
      <div class="sb-cell sb-dates">
        <span class="sb-label">Даты вылета</span>
        <span class="sb-input">
          <DateSlot id="f-date-from" v-model="draft.date_from" label="Вылет не раньше" empty="с ближайшей" :min="today" />
          <span class="sb-dash">—</span>
          <DateSlot
            id="f-date-to"
            v-model="draft.date_to"
            label="Вылет не позже"
            empty="по любую"
            :min="draft.date_from || today"
          />
        </span>
      </div>
      <div class="sb-cell sb-nights">
        <span class="sb-label">Ночей</span>
        <span class="sb-input">
          <label class="sr-only" for="f-nmin">Ночей не меньше</label>
          <input id="f-nmin" v-model.number="draft.nights_min" type="number" min="1" max="30" placeholder="от" inputmode="numeric" />
          <span class="sb-dash">—</span>
          <label class="sr-only" for="f-nmax">Ночей не больше</label>
          <input id="f-nmax" v-model.number="draft.nights_max" type="number" min="1" max="30" placeholder="до" inputmode="numeric" />
        </span>
      </div>
      <div class="sb-cell">
        <label class="sb-label" for="f-adults">Сколько человек</label>
        <select id="f-adults" v-model.number="draft.adults" class="sb-input">
          <option v-for="n in 6" :key="n" :value="n">{{ n }} {{ n === 1 ? 'взрослый' : 'взрослых' }}</option>
        </select>
      </div>
      <button class="btn btn-sun sb-submit" type="submit" :disabled="loading" data-test="submit">
        {{ loading ? 'Ищем…' : 'Найти туры' }}
      </button>
    </div>

    <div class="finder-actions">
      <p v-if="error" class="error-text" role="alert" data-test="date-error">{{ error }}</p>
      <button v-if="hasFilters" class="btn btn-quiet" type="button" @click="reset">Сбросить фильтры</button>
    </div>
  </form>
</template>
