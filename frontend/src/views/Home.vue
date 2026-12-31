<template>
  <div class="home">
    <section class="hero cut">
      <div class="hero-bar" />
      <div>
        <div class="hero-hi">欢迎回来，{{ auth.user?.name }}</div>
        <div class="hero-sub">
          身份：{{ auth.displayRole }} · 学号 {{ auth.user?.student_no }}
        </div>
      </div>
      <div class="hero-status" :class="status">
        <span class="pulse" /> API 联通：{{ statusText }}
      </div>
    </section>

    <div class="grid">
      <section class="panel cut">
        <div class="panel-h">最新公告</div>
        <ul class="ann-list">
          <li v-for="a in recent" :key="a.id" :class="{ unread: !a.is_read }">
            <span class="tag" :class="a.category">{{ a.category }}</span>
            <span class="t">{{ a.title }}</span>
            <span class="rd">{{ a.is_read ? '已读' : '未读' }}</span>
          </li>
          <li v-if="!recent.length" class="empty">暂无公告</li>
        </ul>
      </section>

      <section class="panel cut">
        <div class="panel-h">联通自检</div>
        <div class="checks">
          <div class="check">
            <span>后端 /auth/me</span>
            <b :class="meOk ? 'ok' : 'bad'">{{ meOk ? '正常' : '异常' }}</b>
          </div>
          <div class="check">
            <span>公告接口 GET</span>
            <b :class="annOk ? 'ok' : 'bad'">{{ annOk ? '正常' : '异常' }}</b>
          </div>
          <div class="check">
            <span>当前账号身份</span>
            <b>{{ auth.displayRole }}</b>
          </div>
        </div>
        <el-button class="cut" :loading="loading" @click="reload">重新检测</el-button>
      </section>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '@/utils/request'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const recent = ref([])
const meOk = ref(false)
const annOk = ref(false)
const loading = ref(false)
const status = ref('pending')
const statusText = ref('检测中…')

async function reload() {
  loading.value = true
  status.value = 'pending'
  statusText.value = '检测中…'
  try {
    const me = await api.get('/auth/me')
    meOk.value = me.code === 0
    const ann = await api.get('/announcements?page=1&page_size=5')
    annOk.value = ann.code === 0
    recent.value = ann.data?.items || []
    if (meOk.value && annOk.value) {
      status.value = 'ok'
      statusText.value = '已连接'
    } else {
      status.value = 'bad'
      statusText.value = '部分异常'
    }
  } catch (e) {
    status.value = 'bad'
    statusText.value = '连接失败'
  } finally {
    loading.value = false
  }
}

onMounted(reload)
</script>
