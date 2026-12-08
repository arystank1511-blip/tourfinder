<script setup lang="ts">
import { computed, ref } from 'vue'

// A date inside the search sentence: shows words ("12 марта") instead of the
// browser's "дд.мм.гггг", and opens the native date picker on click.
const props = defineProps<{ id: string; label: string; empty: string; min?: string }>()
const model = defineModel<string>({ required: true })
const input = ref<HTMLInputElement | null>(null)

const text = computed(() => {
  if (!model.value) return props.empty
  const [y, m, d] = model.value.split('-').map(Number)
  return new Date(y ?? 0, (m ?? 1) - 1, d ?? 1).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' })
})

function open() {
  try {
    input.value?.showPicker()
  } catch {
    input.value?.focus() // older browsers: focus is enough to type a date
  }
}
</script>

<template>
  <span class="slot date-slot" :class="{ 'is-empty': !model }" @click="open">
    <span aria-hidden="true">{{ text }}</span>
    <input :id="id" ref="input" v-model="model" type="date" :min="min" :aria-label="label" class="date-native" />
  </span>
  <button v-if="model" type="button" class="slot-clear" :aria-label="`Очистить: ${label}`" @click="model = ''">×</button>
</template>
