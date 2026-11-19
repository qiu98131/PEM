import { onMounted, ref } from 'vue'

const MOBILE_BREAKPOINT = 768

const isMobileState = ref<boolean>(
  typeof window !== 'undefined' ? window.innerWidth < MOBILE_BREAKPOINT : false
)

let listenerInitialized = false

function syncMobileState() {
  if (typeof window === 'undefined') return
  const mobile = window.innerWidth < MOBILE_BREAKPOINT
  isMobileState.value = mobile
  if (typeof document !== 'undefined' && document.body) {
    document.body.classList.toggle('is-mobile', mobile)
  }
}

export function useMobile() {
  if (typeof window !== 'undefined' && !listenerInitialized) {
    listenerInitialized = true
    syncMobileState()
    window.addEventListener('resize', syncMobileState, { passive: true })
  }

  onMounted(() => {
    syncMobileState()
  })

  return {
    isMobile: isMobileState
  }
}
