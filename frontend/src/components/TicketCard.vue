<script setup lang="ts">
import { computed } from 'vue'

import type { Departure } from '../api/types'
import { forGroup, formatDay, formatPrice, MEAL_LABELS, pluralNights } from '../utils/format'
import RouteLine from './RouteLine.vue'

const props = defineProps<{ departure: Departure; adults: number }>()

const day = computed(() => formatDay(props.departure.start_date))
const total = computed(() => props.departure.price_per_adult * props.adults)
const seatsLow = computed(() => props.departure.seats_left <= 3)
const seatsWord = computed(() => (props.departure.seats_left === 1 ? 'место' : 'места'))
</script>

<template>
  <article class="ticket">
    <div class="ticket-main">
      <RouteLine :from="departure.departure_city" :to="departure.tour.city" />
      <p class="route-cities">{{ departure.departure_city }} — {{ departure.tour.city }}, {{ departure.tour.country }}</p>
      <h3 class="hotel">
        {{ departure.tour.hotel }}<span class="stars" :aria-label="`${departure.tour.stars} звёзд`">{{
          '★'.repeat(departure.tour.stars)
        }}</span>
      </h3>
      <p class="ticket-meta">{{ MEAL_LABELS[departure.tour.meal] }}</p>
      <p v-if="seatsLow" class="seats-low">Осталось {{ departure.seats_left }} {{ seatsWord }}</p>
    </div>

    <div class="ticket-stub">
      <div>
        <p class="when">
          <span class="when-day">{{ day.day }}</span>
          <span class="when-rest">{{ day.month }}, {{ day.weekday }}</span>
        </p>
        <p class="nights">{{ pluralNights(departure.nights) }}</p>
      </div>
      <div>
        <p class="price">{{ formatPrice(total) }}</p>
        <p class="price-for">{{ forGroup(adults) }}</p>
      </div>
      <RouterLink
        class="btn btn-sun btn-block"
        :to="{ name: 'departure', params: { id: departure.id }, query: { adults } }"
        :aria-label="`Выбрать ${departure.tour.hotel}, вылет ${day.day} ${day.month}`"
      >
        Выбрать
      </RouterLink>
    </div>
  </article>
</template>
