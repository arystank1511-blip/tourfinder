<script setup lang="ts">
import { computed } from 'vue'

import { airportCode } from '../utils/airports'

const props = defineProps<{ from: string; to: string }>()
const fromCode = computed(() => airportCode(props.from))
const toCode = computed(() => airportCode(props.to))
</script>

<template>
  <p class="route" :aria-label="`Перелёт ${from} — ${to}`">
    <span class="route-from" aria-hidden="true">{{ fromCode }}</span>
    <svg class="route-path" viewBox="0 0 120 14" preserveAspectRatio="none" aria-hidden="true">
      <line x1="2" y1="7" x2="104" y2="7" stroke="currentColor" stroke-width="2" stroke-dasharray="4 5" />
      <path d="M106 1 L118 7 L106 13 Z" fill="currentColor" />
    </svg>
    <span aria-hidden="true">{{ toCode }}</span>
  </p>
</template>
