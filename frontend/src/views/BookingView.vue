<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'

import { api, ApiError } from '../api/client'
import type { Booking } from '../api/types'
import AppHeader from '../components/AppHeader.vue'
import RouteLine from '../components/RouteLine.vue'
import { useCountdown } from '../composables/useCountdown'
import { formatCountdown, formatDate, formatPrice, pluralNights, STATUS_LABELS } from '../utils/format'

const route = useRoute()
const bookingId = String(route.params.id)

const booking = ref<Booking | null>(null)
const error = ref<string | null>(null)
const busy = ref(false)

const pending = computed(() => booking.value?.status === 'pending_payment')
const closed = computed(() => booking.value?.status === 'cancelled' || booking.value?.status === 'expired')
const deadline = computed(() => (pending.value ? (booking.value?.expires_at ?? null) : null))
const { msLeft } = useCountdown(deadline, () => load())

async function load() {
  try {
    booking.value = await api.booking(bookingId)
    error.value = null
  } catch (e) {
    error.value = e instanceof ApiError ? e.message : 'Не удалось загрузить бронь'
  }
}

async function run(action: () => Promise<void>) {
  busy.value = true
  error.value = null
  try {
    await action()
  } catch (e) {
    error.value = e instanceof ApiError ? e.message : 'Действие не выполнено. Попробуйте ещё раз.'
    await load()
  } finally {
    busy.value = false
  }
}

const pay = () =>
  run(async () => {
    const payment = await api.startPayment(bookingId)
    window.location.assign(payment.checkout_url) // the bank's payment page
  })

const cancel = () =>
  run(async () => {
    booking.value = await api.cancelBooking(bookingId)
  })

onMounted(load)
</script>

<template>
  <div class="band">
    <AppHeader />
  </div>

  <main class="wrap pass-page">
    <RouterLink class="back back-dark" :to="{ name: 'search' }">К поиску туров</RouterLink>

    <div v-if="!booking && error" class="notice is-error" role="alert">
      <h2>Бронь не найдена</h2>
      <p>{{ error }}</p>
      <RouterLink class="btn" :to="{ name: 'search' }">Найти тур</RouterLink>
    </div>
    <div v-else-if="!booking" class="pass skeleton-block" aria-busy="true" />

    <article v-else class="pass" aria-labelledby="pass-title">
      <div v-if="booking.status === 'paid'" class="stamp" role="status">Оплачено</div>
      <div v-else-if="closed" class="stamp is-void">{{ STATUS_LABELS[booking.status] }}</div>

      <div class="pass-top">
        <RouteLine :from="booking.departure.departure_city" :to="booking.departure.tour.city" />
        <p id="pass-title">{{ booking.departure.tour.hotel }}, {{ booking.departure.tour.city }}</p>
      </div>

      <div class="pass-body">
        <dl class="pass-grid">
          <div><dt>Турист</dt><dd>{{ booking.customer_name }}</dd></div>
          <div><dt>Вылет</dt><dd>{{ formatDate(booking.departure.start_date) }}</dd></div>
          <div><dt>Проживание</dt><dd>{{ pluralNights(booking.departure.nights) }}</dd></div>
          <div><dt>Туристов</dt><dd>{{ booking.adults }}</dd></div>
          <div><dt>Номер брони</dt><dd>{{ booking.id.slice(0, 8).toUpperCase() }}</dd></div>
          <div><dt>Сумма</dt><dd>{{ formatPrice(booking.total_price) }}</dd></div>
        </dl>
      </div>

      <div class="pass-stub">
        <p class="status-line" data-test="status">Статус: <strong>{{ STATUS_LABELS[booking.status] }}</strong></p>
        <p v-if="error" class="error-text" role="alert">{{ error }}</p>

        <template v-if="pending">
          <div>
            <p class="muted">Места закреплены за вами ещё</p>
            <p class="countdown" data-test="timer" aria-live="off">{{ formatCountdown(msLeft) }}</p>
          </div>
          <div class="actions">
            <button class="btn btn-sun" :disabled="busy" @click="pay">Оплатить {{ formatPrice(booking.total_price) }}</button>
            <button class="btn btn-quiet" :disabled="busy" @click="cancel">Отменить бронь</button>
          </div>
        </template>

        <p v-else-if="booking.status === 'paid'">Ваучер и билеты отправим на {{ booking.email }}. Хорошей поездки!</p>

        <div v-else class="actions">
          <RouterLink class="btn btn-sun" :to="{ name: 'departure', params: { id: booking.departure.id } }">
            Забронировать снова
          </RouterLink>
        </div>
      </div>
    </article>
  </main>
</template>
