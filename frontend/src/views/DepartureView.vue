<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { api, ApiError } from '../api/client'
import type { Departure } from '../api/types'
import AppHeader from '../components/AppHeader.vue'
import BookingForm from '../components/BookingForm.vue'
import RouteLine from '../components/RouteLine.vue'
import { formatDate, formatPrice, MEAL_LABELS, pluralNights } from '../utils/format'
import type { BookingFormValues } from '../utils/validation'

const route = useRoute()
const router = useRouter()

const departure = ref<Departure | null>(null)
const loadError = ref<string | null>(null)
const submitError = ref<string | null>(null)
const submitting = ref(false)
const initialAdults = Number(route.query.adults) || 2

// One key per opened form: a double click or a network retry reuses it,
// and the server returns the existing booking instead of a second one.
const idempotencyKey = crypto.randomUUID()

async function load() {
  loadError.value = null
  try {
    departure.value = await api.departure(Number(route.params.id))
  } catch (e) {
    loadError.value = e instanceof ApiError ? e.message : 'Не удалось загрузить тур'
  }
}

async function book(values: BookingFormValues) {
  if (!departure.value || submitting.value) return
  submitting.value = true
  submitError.value = null
  try {
    const booking = await api.createBooking({ departure_id: departure.value.id, ...values }, idempotencyKey)
    await router.push({ name: 'booking', params: { id: booking.id } })
  } catch (e) {
    submitError.value = e instanceof ApiError ? e.message : 'Не удалось создать бронь'
    if (e instanceof ApiError && e.code === 'not_enough_seats') await load() // show the fresh seat count
  } finally {
    submitting.value = false
  }
}

function backToSearch() {
  // keep the person's filters if they came from the search page
  if (window.history.state?.back) router.back()
  else router.push({ name: 'search' })
}

onMounted(load)
</script>

<template>
  <div class="band">
    <AppHeader />
    <div class="wrap">
      <a href="/" class="back" @click.prevent="backToSearch">Назад к турам</a>
      <div v-if="departure" class="trip-head">
        <RouteLine :from="departure.departure_city" :to="departure.tour.city" />
        <h1>
          {{ departure.tour.hotel }}<span class="stars" :aria-label="`${departure.tour.stars} звёзд`">{{
            '★'.repeat(departure.tour.stars)
          }}</span>
        </h1>
        <p>{{ departure.tour.city }}, {{ departure.tour.country }}. {{ departure.tour.description }}</p>
      </div>
      <div v-else class="trip-head" aria-busy="true" />
    </div>
  </div>

  <main class="wrap">
    <div v-if="loadError" class="trip">
      <div class="notice is-error" role="alert">
        <h2>Тур не открылся</h2>
        <p>{{ loadError }}</p>
        <button class="btn" @click="load">Повторить</button>
      </div>
    </div>

    <div v-else-if="departure" class="trip">
      <section class="sheet" aria-labelledby="trip-facts">
        <h2 id="trip-facts">Что входит</h2>
        <dl class="facts">
          <div><dt>Вылет</dt><dd>{{ formatDate(departure.start_date) }}, {{ departure.departure_city }}</dd></div>
          <div><dt>Проживание</dt><dd>{{ pluralNights(departure.nights) }}</dd></div>
          <div><dt>Питание</dt><dd>{{ MEAL_LABELS[departure.tour.meal] }}</dd></div>
          <div><dt>Цена на человека</dt><dd>{{ formatPrice(departure.price_per_adult) }}</dd></div>
          <div><dt>Свободных мест</dt><dd data-test="seats">{{ departure.seats_left }}</dd></div>
        </dl>
        <p class="trip-note">
          В цену входят перелёт туда и обратно, трансфер из аэропорта, проживание и страховка. Ваучер и билеты придут на
          почту после оплаты.
        </p>
      </section>

      <section class="sheet" aria-labelledby="booking-title">
        <h2 id="booking-title">Бронирование</h2>
        <div v-if="departure.seats_left < 1" class="notice">
          <p>На эту дату мест не осталось. Посмотрите другие даты этого отеля в поиске.</p>
        </div>
        <template v-else>
          <p v-if="submitError" class="error-text form-alert" role="alert">{{ submitError }}</p>
          <BookingForm
            :key="departure.seats_left"
            :price-per-adult="departure.price_per_adult"
            :seats-left="departure.seats_left"
            :initial-adults="initialAdults"
            :submitting="submitting"
            @submit="book"
          />
        </template>
      </section>
    </div>
  </main>
</template>
