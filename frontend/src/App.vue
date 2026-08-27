<template>
  <router-view />
</template>

<script setup>
import { onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'

// 解决钉钉授权扫码后在 iframe 小框内重定向的问题：强制顶层窗口打开首页
if (window.top && window.self !== window.top) {
  try {
    window.top.location.href = window.self.location.href
  } catch (e) {
    console.warn('Frame bust error:', e)
  }
}

const authStore = useAuthStore()
onMounted(() => {
  authStore.initAuth()
})
</script>

<style>
#app {
  min-height: 100vh;
}
</style>
