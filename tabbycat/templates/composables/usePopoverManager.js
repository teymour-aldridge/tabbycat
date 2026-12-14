import { createPopper } from '@popperjs/core'
import { onScopeDispose, ref, watch } from 'vue'

// Only the open cell needs to be notified when another popover opens.
let closeActive = null

export function usePopoverManager (position = createPopper) {
  const container = ref(null)
  const popover = ref(null)
  const placement = ref(null)
  let closeTimer

  const close = () => {
    clearTimeout(closeTimer)
    if (closeActive === close) closeActive = null
    placement.value = null
  }

  const open = (side) => {
    closeActive?.()
    closeActive = close
    placement.value = side
  }

  const toggle = (event) => {
    if (event.pointerType !== 'touch' && event.pointerType !== 'pen') return
    if (placement.value) {
      clearTimeout(closeTimer)
      closeTimer = setTimeout(close, 150)
    } else {
      open('right-end')
    }
  }

  // Wait for v-if to mount the panel. Vue runs cleanup on close and unmount.
  watch(placement, (side, previous, onCleanup) => {
    if (!side) return
    const instance = position(container.value, popover.value, {
      placement: side,
      strategy: 'fixed',
      modifiers: [{ name: 'offset', options: { offset: [10, -20] } }],
    })
    onCleanup(() => instance.destroy())
  }, { flush: 'post' })
  onScopeDispose(close)

  return { container, popover, placement, open, close, toggle }
}
