import { computed, onBeforeUnmount, ref, watch, type Ref } from 'vue'

/** Milliseconds left until `deadline` (ISO string), ticking every second. */
export function useCountdown(deadline: Ref<string | null>, onExpire?: () => void) {
  const now = ref(Date.now())
  let timer: ReturnType<typeof setInterval> | undefined
  let fired = false

  const msLeft = computed(() => (deadline.value ? new Date(deadline.value).getTime() - now.value : 0))

  function stop() {
    if (timer) clearInterval(timer)
    timer = undefined
  }

  watch(
    deadline,
    (value) => {
      stop()
      fired = false
      now.value = Date.now()
      if (!value) return
      timer = setInterval(() => {
        now.value = Date.now()
        if (msLeft.value <= 0 && !fired) {
          fired = true
          stop()
          onExpire?.()
        }
      }, 1000)
    },
    { immediate: true },
  )

  onBeforeUnmount(stop)
  return { msLeft }
}
