<template>
  <div class="login-wrap">
    <div class="login-card cut">
      <div class="brand">
        <div class="brand-mark">班</div>
        <div>
          <div class="brand-title">班级事务管理系统</div>
          <div class="brand-sub">班务调度台 · CLASS OPS</div>
        </div>
      </div>

      <!-- 登录 -->
      <template v-if="mode === 'login'">
        <h2 class="form-title">登 录</h2>
        <el-form :model="loginForm" label-position="top" @submit.prevent="onLogin">
          <el-form-item label="学号">
            <el-input v-model="loginForm.student_no" placeholder="请输入学号" size="large" />
          </el-form-item>
          <el-form-item label="密码">
            <el-input
              v-model="loginForm.password"
              type="password"
              show-password
              placeholder="请输入密码"
              size="large"
              @keyup.enter="onLogin"
            />
          </el-form-item>
          <el-button class="login-btn cut" type="primary" size="large" :loading="loading" @click="onLogin">
            进入调度台
          </el-button>
        </el-form>
        <div class="switch-line">
          还没有账号？<el-button link type="primary" @click="switchMode('register')">注册一个</el-button>
        </div>
      </template>

      <!-- 注册 -->
      <template v-else>
        <h2 class="form-title">注 册</h2>
        <el-form :model="regForm" label-position="top" @submit.prevent="onRegister">
          <el-form-item label="学号">
            <el-input v-model="regForm.student_no" placeholder="用于登录的学号" size="large" />
          </el-form-item>
          <el-form-item label="姓名">
            <el-input v-model="regForm.name" placeholder="真实姓名" size="large" />
          </el-form-item>
          <el-form-item label="手机号（选填）">
            <el-input v-model="regForm.phone" placeholder="选填" size="large" />
          </el-form-item>
          <el-form-item label="密码">
            <el-input
              v-model="regForm.password"
              type="password"
              show-password
              placeholder="至少 6 位"
              size="large"
            />
          </el-form-item>
          <el-form-item label="确认密码">
            <el-input
              v-model="regForm.confirm_password"
              type="password"
              show-password
              placeholder="再次输入密码"
              size="large"
              @keyup.enter="onRegister"
            />
          </el-form-item>
          <el-button class="login-btn cut" type="primary" size="large" :loading="loading" @click="onRegister">
            注册并进入
          </el-button>
        </el-form>
        <div class="switch-line">
          已有账号？<el-button link type="primary" @click="switchMode('login')">去登录</el-button>
        </div>
      </template>

      <div v-if="err" class="login-err">{{ err }}</div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import api from '@/utils/request'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const mode = ref('login')
const loading = ref(false)
const err = ref('')

// 预填班主任学号；密码不预填，避免旧口令误导（当前密码见 backend/.env 的 TEACHER_INIT_PASSWORD）
const loginForm = ref({ student_no: '100001', password: '' })
const regForm = ref({ student_no: '', name: '', phone: '', password: '', confirm_password: '' })

function switchMode(m) {
  err.value = ''
  mode.value = m
}

async function onLogin() {
  err.value = ''
  loading.value = true
  try {
    await auth.login(loginForm.value.student_no, loginForm.value.password)
    await auth.fetchMe()
    router.push(route.query.redirect || '/home')
  } catch (e) {
    err.value = e.message || '登录失败'
  } finally {
    loading.value = false
  }
}

async function onRegister() {
  err.value = ''
  loading.value = true
  try {
    const res = await api.post('/auth/register', { ...regForm.value })
    if (res.code !== 0) {
      err.value = res.msg || '注册失败'
      return
    }
    // 注册成功后端直接返回 token，自动登录
    auth.setAuth(res.data.access_token, res.data.user)
    ElMessage.success('注册成功，欢迎加入')
    router.push(route.query.redirect || '/home')
  } catch (e) {
    err.value = e.message || '注册失败，请稍后重试'
  } finally {
    loading.value = false
  }
}
</script>
