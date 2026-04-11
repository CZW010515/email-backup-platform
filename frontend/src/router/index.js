import { createRouter, createWebHistory } from 'vue-router'
import Home from '@/views/Home.vue'
import BackupRecords from '@/views/BackupRecords.vue'
import BackupDetail from '@/views/BackupDetail.vue'
import RestoreRecords from '@/views/RestoreRecords.vue'
import Profile from '@/views/Profile.vue'
import MailSecurity from '@/views/MailSecurity.vue'
import Login from '@/views/Login.vue'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: Login
  },
  {
    path: '/',
    name: 'Home',
    component: Home
  },
  {
    path: '/backup-records',
    name: 'BackupRecords',
    component: BackupRecords
  },
  {
    path: '/backup-records/:id',
    name: 'BackupDetail',
    component: BackupDetail
  },
  {
    path: '/restore-records',
    name: 'RestoreRecords',
    component: RestoreRecords
  },
  {
    path: '/profile',
    name: 'Profile',
    component: Profile
  },
  {
    path: '/mail-security',
    name: 'MailSecurity',
    component: MailSecurity
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 简单路由守卫：未登录跳转登录页
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  // 允许访问登录页
  if (to.path === '/login') {
    // 如果已登录，访问登录页时重定向到首页
    if (token) {
      return next('/')
    }
    return next()
  }
  // 其他页面需要登录
  if (!token) {
    return next('/login')
  }
  next()
})

export default router

