<script setup lang="ts">
import { PhCaretLeft, PhCaretRight } from "@phosphor-icons/vue";
import { onBeforeUnmount } from "vue";

import { clampWidth } from "../model/panels";

const props = defineProps<{
  width: number;
  folded: boolean;
  label: string;
}>();
const emit = defineEmits<{
  (event: "update:width", width: number): void;
  (event: "update:folded", folded: boolean): void;
}>();

let startX = 0;
let startWidth = 0;

function onMove(event: PointerEvent): void {
  const delta = event.clientX - startX;
  emit("update:width", clampWidth(startWidth + delta));
}

function onUp(): void {
  window.removeEventListener("pointermove", onMove);
  window.removeEventListener("pointerup", onUp);
  document.body.classList.remove("resizing");
}

function onDown(event: PointerEvent): void {
  if (props.folded) return;
  event.preventDefault();
  startX = event.clientX;
  startWidth = props.width;
  document.body.classList.add("resizing");
  window.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", onUp);
}

function onKey(event: KeyboardEvent): void {
  const step = event.shiftKey ? 40 : 10;

  if (event.key === "ArrowRight") emit("update:width", clampWidth(props.width + step));
  else if (event.key === "ArrowLeft") emit("update:width", clampWidth(props.width - step));
  else return;
  event.preventDefault();
}

onBeforeUnmount(onUp);
</script>

<template>
  <div class="side left" :class="{ folded }" :style="{ width: folded ? undefined : `${width}px` }">
    <div v-show="!folded" class="content"><slot /></div>
    <div class="edge">
      <div
        class="grip"
        role="separator"
        aria-orientation="vertical"
        :aria-label="`Width of the ${label}`"
        :aria-valuenow="width"
        :tabindex="folded ? -1 : 0"
        title="Drag to change the width, double-click to fold"
        @pointerdown="onDown"
        @dblclick="emit('update:folded', !folded)"
        @keydown="onKey"
      />
      <button
        class="tab"
        :title="folded ? `Show the ${label}` : `Fold the ${label}`"
        :aria-label="folded ? `Show the ${label}` : `Fold the ${label}`"
        @click="emit('update:folded', !folded)"
      >
        <component :is="folded ? PhCaretRight : PhCaretLeft" :size="11" weight="bold" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.side {
  position: relative;
  display: flex;
  flex: none;
  min-height: 0;
}

.side.left {
  border-right: 1px solid var(--line);
}

.side.folded {
  width: 14px;
  background: var(--panel);
}

.content {
  display: flex;
  flex: 1;
  min-width: 0;
  min-height: 0;
}

.content :deep(> *) {
  flex: 1;
  width: auto;
  min-width: 0;
}

/* the edge towards the canvas: the grip over its height, the buttons on it */
.edge {
  position: absolute;
  top: 0;
  bottom: 0;
  z-index: 6;
  width: 9px;
}

.side.left .edge {
  right: -5px;
}

.side.folded .edge {
  right: 0;
  left: 0;
  width: auto;
}

.grip {
  position: absolute;
  inset: 0;
  cursor: col-resize;
  outline: none;
}

.side.folded .grip {
  cursor: default;
}

.grip::after {
  position: absolute;
  top: 0;
  bottom: 0;
  left: 4px;
  width: 1px;
  background: transparent;
  content: "";
  transition: background 0.1s;
}

.grip:hover::after,
.grip:focus-visible::after,
:global(body.resizing) .grip::after {
  left: 3px;
  width: 3px;
  background: var(--accent);
}

.tab {
  position: absolute;
  top: 50%;
  left: 50%;
  display: grid;
  place-items: center;
  width: 14px;
  height: 34px;
  padding: 0;
  border: 1px solid var(--line-strong);
  border-radius: 4px;
  background: var(--raised);
  color: var(--muted);
  cursor: pointer;
  opacity: 0;
  transform: translate(-50%, -50%);
  transition: opacity 0.1s;
}

.edge:hover .tab,
.tab:focus-visible,
.side.folded .tab {
  opacity: 1;
}

.tab:hover {
  color: var(--text);
  border-color: var(--accent);
}
@media (max-width: 959px) {
  .side:not(.folded) {
    max-width: min(320px, 46vw);
  }
  .tab {
    opacity: 1;
  }
}
</style>
