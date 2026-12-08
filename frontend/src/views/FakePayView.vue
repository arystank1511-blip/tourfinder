<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { api, ApiError } from '../api/client'
import type { FakeCheckout } from '../api/types'
import { formatPrice } from '../utils/format'

// Stands in for the acquiring bank's hosted payment page, so it deliberately
// does not look like the rest of the site.
const route = useRoute()
const router = useRouter()
const providerRef = String(route.params.ref)

const checkout = ref<FakeCheckout | null>(null)
const error = ref<string | null>(null)
const busy = ref(false)

onMounted(async () => {
  try {
    checkout.value = await api.fakeCheckout(providerRef)
  } catch (e) {
    error.value = e instanceof ApiError ? e.message : 'Платёж не найден'
  }
})

async function complete(result: 'succeeded' | 'failed') {
  busy.value = true
  try {
    const done = await api.fakeComplete(providerRef, result)
    await router.replace({ name: 'booking', params: { id: done.booking_id } })
  } catch (e) {
    error.value = e instanceof ApiError ? e.message : 'Оплата не прошла'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <main class="bank">
    <p class="bank-name">Тестовый банк</p>
    <p v-if="error" class="error-text" role="alert">{{ error }}</p>
    <template v-else-if="checkout">
      <p class="bank-amount">{{ formatPrice(checkout.amount) }}</p>
      <p class="muted">Платёж TourFinder. Это тестовая страница: деньги не списываются, выберите исход оплаты.</p>
      <div class="actions">
        <button class="btn btn-sun" :disabled="busy" @click="complete('succeeded')">Оплата прошла</button>
        <button class="btn" :disabled="busy" @click="complete('failed')">Банк отклонил</button>
      </div>
    </template>
    <p v-else class="muted">Загружаем платёж…</p>
  </main>
</template>
