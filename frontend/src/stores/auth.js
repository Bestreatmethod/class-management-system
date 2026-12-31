import { defineStore } from 'pinia'
import api from '@/utils/request'

const ROLE_MAP = {
  monitor: '班长',
  league_secretary: '团支书',
  study_committee: '学习委员',
  life_committee: '生活委员',
  member: '成员',
}

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    user: JSON.parse(localStorage.getItem('user') || 'null'),
  }),
  getters: {
    isLoggedIn: (s) => !!s.token,
    isTeacher: (s) => s.user?.system_role === 'teacher',
    displayRole: (s) => {
      if (!s.user) return ''
      if (s.user.system_role === 'teacher') return '班主任'
      return ROLE_MAP[s.user.role_in_class] || '成员'
    },
  },
  actions: {
    setAuth(token, user) {
      this.token = token
      this.user = user
      localStorage.setItem('token', token)
      localStorage.setItem('user', JSON.stringify(user))
    },
    async login(student_no, password) {
      const res = await api.post('/auth/login', { student_no, password })
      if (res.code !== 0) throw new Error(res.msg || '登录失败')
      this.setAuth(res.data.access_token, res.data.user)
      return res.data.user
    },
    async fetchMe() {
      const res = await api.get('/auth/me')
      if (res.code !== 0) throw new Error(res.msg || '获取用户信息失败')
      this.user = res.data
      localStorage.setItem('user', JSON.stringify(res.data))
      return res.data
    },
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    },
  },
})
