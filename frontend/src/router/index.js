import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

import Login from '@/views/Login.vue'
import Layout from '@/views/Layout.vue'
import Home from '@/views/Home.vue'
import Announcements from '@/views/Announcements.vue'
import Files from '@/views/Files.vue'
import Leaves from '@/views/Leaves.vue'
import Votes from '@/views/Votes.vue'
import Activities from '@/views/Activities.vue'
import ClassSettings from '@/views/ClassSettings.vue'
import Members from '@/views/Members.vue'

const routes = [
  { path: '/login', name: 'login', component: Login, meta: { public: true } },
  {
    path: '/',
    component: Layout,
    redirect: '/home',
    children: [
      { path: 'home', name: 'home', component: Home, meta: { title: '调度总览' } },
      { path: 'announcements', name: 'announcements', component: Announcements, meta: { title: '通知' } },
      { path: 'files', name: 'files', component: Files, meta: { title: '文件' } },
      { path: 'leaves', name: 'leaves', component: Leaves, meta: { title: '请假' } },
      { path: 'votes', name: 'votes', component: Votes, meta: { title: '投票' } },
      { path: 'activities', name: 'activities', component: Activities, meta: { title: '活动' } },
      { path: 'members', name: 'members', component: Members, meta: { title: '成员' } },
      { path: 'settings', name: 'settings', component: ClassSettings, meta: { title: '班级设置' } },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/home' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (!to.meta.public && !auth.isLoggedIn) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (to.path === '/login' && auth.isLoggedIn) {
    return { path: '/home' }
  }
})

export default router
