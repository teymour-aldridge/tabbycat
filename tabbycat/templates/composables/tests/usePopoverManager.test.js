import assert from 'node:assert/strict'
import { test } from 'node:test'
import { effectScope, nextTick } from 'vue'
import { usePopoverManager } from '../usePopoverManager.js'

test('only open panels need positioning, and closing or removing a cell releases it', async (t) => {
  const events = []
  const scope = effectScope()
  t.after(() => scope.stop())
  const cell = () => scope.run(() => usePopoverManager((anchor, panel, options) => {
    events.push([anchor, panel, options.placement])
    return { destroy: () => events.push('destroy') }
  }))
  const first = cell()
  const second = cell()
  first.open('bottom')
  first.close()
  await nextTick()
  assert.deepEqual(events, [])

  first.container.value = 'cell'
  first.open('bottom')
  first.popover.value = 'panel'
  await nextTick()
  assert.deepEqual(events, [['cell', 'panel', 'bottom']])

  second.toggle({ pointerType: 'mouse' })
  assert.equal(first.placement.value, 'bottom')
  second.container.value = 'other'
  second.toggle({ pointerType: 'touch' })
  second.popover.value = 'other panel'
  await nextTick()
  assert.equal(first.placement.value, null)
  assert.deepEqual(events.slice(1), ['destroy', ['other', 'other panel', 'right-end']])
  scope.stop()
  assert.equal(events.at(-1), 'destroy')
})
