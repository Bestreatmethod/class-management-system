<template>
  <div class="layout">
    <aside class="side cut">
      <div class="side-brand">
        <span class="dot" />
        <span>班务调度台</span>
      </div>
      <nav class="side-nav">
        <router-link
          v-for="m in menus"
          :key="m.path"
          :to="m.path"
          class="nav-item"
          active-class="active"
        >
          <span class="nav-ico">{{ m.ico }}</span>
          <span>{{ m.title }}</span>
        </router-link>
      </nav>
    </aside>

    <div class="main">
      <header class="topbar cut">
        <div class="tb-title">{{ currentTitle }}</div>
        <div class="tb-user">
          <span class="role-badge" :class="{ teacher: auth.isTeacher }">{{ auth.displayRole }}</span>
          <span class="uname">{{ auth.user?.name }}</span>
          <el-button text size="small" @click="onLogout">退出</el-button>
        </div>
      </header>
      <main class="content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const menus = [
  { path: '/home', title: '调度总览', ico: '◎' },
  { path: '/announcements', title: '通知', ico: '✉' },
  { path: '/files', title: '文件', ico: '▤' },
  { path: '/leaves', title: '请假', ico: '⤓' },
  { path: '/votes', title: '投票', ico: '◉' },
  { path: '/activities', title: '活动', ico: '✦' },
  { path: '/members', title: '成员', ico: '☰' },
  { path: '/settings', title: '班级设置', ico: '⚙' },
]

const currentTitle = computed(() => route.meta.title || '班务调度台')

function onLogout() {
  auth.logout()
  router.push('/login')
}
</script>
