<template>
  <div class="ph cut">
    <div class="ph-ico">⛭</div>
    <div class="ph-title">{{ title }} 模块</div>
    <div class="ph-sub">建设中 · 后端接口已就绪，前端页面待实现</div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const title = computed(() => route.meta.title || '该')
</script>
