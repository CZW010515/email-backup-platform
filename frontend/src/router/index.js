import { createRouter, createWebHistory } from 'vue-router'
import BackupRecords from '@/views/BackupRecords.vue'
import BackupDetail from '@/views/BackupDetail.vue'
import RestoreRecords from '@/views/RestoreRecords.vue'

const routes = [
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

export default router

