import { createRouter, createWebHistory } from 'vue-router'
import BackupRecords from '@/views/BackupRecords.vue'
import BackupDetail from '@/views/BackupDetail.vue'
import RestoreRecords from '@/views/RestoreRecords.vue'
import Login from '@/views/Login.vue'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: Login
  },
  {
    path: '/',
    redirect: '/backup-records'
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
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 简单路由守卫：未登录跳转登录页
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  if (to.path === '/login') {
    return next()
  }
  if (!token) {
    return next('/login')
  }
  next()
})

export default router

