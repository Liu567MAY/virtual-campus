<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { createScene } from './three/scene/createScene'

const canvas = ref<HTMLCanvasElement>()
const modelState = ref<'loading' | 'loaded' | 'error'>('loading')
const modelStatus = ref('正在加载校园测试场景…')
const meshCount = ref('')
const nodeCount = ref('')
const modelSize = ref('')
let destroyScene: (() => void) | undefined

function formatDimension(value: number): string {
  return Number(value.toFixed(1)).toString()
}

onMounted(() => {
  if (canvas.value) {
    destroyScene = createScene(canvas.value, {
      onModelLoaded(report) {
        modelState.value = 'loaded'
        meshCount.value = String(report.meshCount)
        nodeCount.value = String(report.nodeCount)
        modelSize.value = [report.size.x, report.size.y, report.size.z]
          .map(formatDimension)
          .join(' × ')
        modelStatus.value = `校园测试场景已加载 · ${modelSize.value} m`
      },
      onModelError(error) {
        modelState.value = 'error'
        modelStatus.value = `校园测试场景加载失败，已保留占位场景：${error.message}`
      },
    })
  }
})

onBeforeUnmount(() => destroyScene?.())
</script>

<template>
  <main class="scene-shell">
    <canvas ref="canvas" aria-label="Three.js 校园测试场景"></canvas>
    <p
      id="model-status"
      class="model-status"
      :data-state="modelState"
      :data-mesh-count="meshCount"
      :data-node-count="nodeCount"
      :data-size="modelSize"
      role="status"
    >
      {{ modelStatus }}
    </p>
  </main>
</template>

<style>
* {
  box-sizing: border-box;
}

html,
body,
#app {
  width: 100%;
  height: 100%;
  margin: 0;
}

body {
  overflow: hidden;
  background: #9ed7e8;
}

.scene-shell,
canvas {
  display: block;
  width: 100%;
  height: 100%;
}

.scene-shell {
  position: relative;
}

.model-status {
  position: absolute;
  top: 0.75rem;
  left: 0.75rem;
  max-width: calc(100% - 1.5rem);
  margin: 0;
  padding: 0.45rem 0.7rem;
  border: 1px solid rgb(255 255 255 / 35%);
  border-radius: 0.5rem;
  color: #f7fbff;
  background: rgb(17 37 46 / 78%);
  box-shadow: 0 0.25rem 0.75rem rgb(13 30 38 / 18%);
  font: 500 0.85rem/1.4 system-ui, sans-serif;
  pointer-events: none;
}
</style>
