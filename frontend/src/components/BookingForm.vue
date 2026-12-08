<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'

import { formatPrice } from '../utils/format'
import { validateBooking, type BookingFormErrors, type BookingFormValues } from '../utils/validation'

const props = defineProps<{
  pricePerAdult: number
  seatsLeft: number
  initialAdults: number
  submitting: boolean
}>()
const emit = defineEmits<{ submit: [values: BookingFormValues] }>()

const values = reactive<BookingFormValues>({
  customer_name: '',
  phone: '',
  email: '',
  adults: Math.min(Math.max(props.initialAdults, 1), Math.max(props.seatsLeft, 1)),
})
const errors = ref<BookingFormErrors>({})
const attempted = ref(false)
const maxAdults = computed(() => Math.max(1, Math.min(6, props.seatsLeft)))
const total = computed(() => props.pricePerAdult * values.adults)

// after the first submit, errors update as the person types and disappear once fixed
watch(values, () => {
  if (attempted.value) errors.value = validateBooking(values, props.seatsLeft)
})

function submit() {
  attempted.value = true
  errors.value = validateBooking(values, props.seatsLeft)
  if (Object.keys(errors.value).length === 0) emit('submit', { ...values })
}
</script>

<template>
  <form class="form" @submit.prevent="submit" novalidate>
    <label class="field">
      <span class="field-label">Сколько вас летит</span>
      <select v-model.number="values.adults" data-test="adults" :aria-invalid="Boolean(errors.adults)">
        <option v-for="n in maxAdults" :key="n" :value="n">{{ n }}</option>
      </select>
      <small v-if="errors.adults" class="error-text">{{ errors.adults }}</small>
    </label>

    <label class="field">
      <span class="field-label">Имя и фамилия, как в паспорте</span>
      <input
        v-model="values.customer_name"
        autocomplete="name"
        data-test="name"
        :aria-invalid="Boolean(errors.customer_name)"
      />
      <small v-if="errors.customer_name" class="error-text" data-test="name-error">{{ errors.customer_name }}</small>
    </label>

    <label class="field">
      <span class="field-label">Телефон</span>
      <input
        v-model="values.phone"
        type="tel"
        autocomplete="tel"
        placeholder="+7 707 000 00 00"
        data-test="phone"
        :aria-invalid="Boolean(errors.phone)"
      />
      <small v-if="errors.phone" class="error-text" data-test="phone-error">{{ errors.phone }}</small>
    </label>

    <label class="field">
      <span class="field-label">Почта для ваучера</span>
      <input
        v-model="values.email"
        type="email"
        autocomplete="email"
        data-test="email"
        :aria-invalid="Boolean(errors.email)"
      />
      <small v-if="errors.email" class="error-text" data-test="email-error">{{ errors.email }}</small>
    </label>

    <div class="total">
      <span>Итого</span>
      <strong data-test="total">{{ formatPrice(total) }}</strong>
    </div>

    <button class="btn btn-sun btn-block" type="submit" :disabled="submitting" data-test="submit">
      {{ submitting ? 'Бронируем…' : 'Забронировать' }}
    </button>
    <p class="form-hint">Места закрепятся за вами на 15 минут, пока вы оплачиваете.</p>
  </form>
</template>
