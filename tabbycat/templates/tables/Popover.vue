<script setup>
import SvgIcon from '../components/SvgIcon.vue'
import { usePopoverManager } from '../composables/usePopoverManager.js'

defineProps({
  cellData: Object,
})

const { container, popover, placement, open, close, toggle } = usePopoverManager()
</script>

<template>
  <div
    ref="container"
    class="touch-target"
    @pointerup="toggle"
  >
    <div
      class="hover-target"
      @pointerenter="$event.pointerType === 'mouse' && open('bottom')"
      @pointerleave="$event.pointerType === 'mouse' && close()"
    >
      <slot>
        {{ cellData.content }}
      </slot>

      <div
        v-if="placement"
        ref="popover"
        class="popover bs-popover-bottom"
        role="tooltip"
      >
        <div class="popover-header d-flex">
          <h6
            v-if="cellData.title"
            class="flex-grow-1"
            v-html="cellData.title"
          />
          <div
            class="popover-close"
            @click="close"
            @tap="close"
          >
            <svg-icon
              name="x"
              class="hoverable text-danger"
            />
          </div>
        </div>
        <div class="popover-body">
          <div class="list-group list-group-item-flush">
            <div
              v-for="item in cellData.content"
              class="list-group-item"
            >
              <a
                v-if="item.link"
                :href="item.link"
                v-html="item.text"
              />
              <span
                v-else
                v-html="item.text"
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
