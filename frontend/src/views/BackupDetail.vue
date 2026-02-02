<template>
  <div class="backup-detail">
    <el-card>
      <template #header>
        <div class="card-header">
          <el-button @click="$router.back()">
            <el-icon><ArrowLeft /></el-icon>
            返回
          </el-button>
          <span>备份详情</span>
        </div>
      </template>

      <div v-if="loading" v-loading="loading" style="min-height: 200px"></div>
      
      <div v-else>
        <!-- 备份信息 -->
        <el-descriptions title="备份信息" :column="2" border>
          <el-descriptions-item label="备份ID">{{ detail.id }}</el-descriptions-item>
          <el-descriptions-item label="备份时间">{{ formatDateTime(detail.backup_time) }}</el-descriptions-item>
          <el-descriptions-item label="邮件数量">{{ detail.mail_count }}</el-descriptions-item>
          <el-descriptions-item label="备份大小">{{ detail.backup_size_mb }} MB</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="detail.status === 'success' ? 'success' : 'danger'">
              {{ detail.status === 'success' ? '成功' : '失败' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="加密方式">{{ detail.encryption_method }}</el-descriptions-item>
          <el-descriptions-item label="备份路径" :span="2">{{ detail.backup_path }}</el-descriptions-item>
        </el-descriptions>

        <!-- 邮件列表 -->
        <el-divider />
        <div class="mail-list-header">
          <h3>邮件列表</h3>
          <el-button 
            v-if="selectedMails.length > 0" 
            type="primary" 
            @click="handleRestore"
          >
            恢复选中邮件 ({{ selectedMails.length }})
          </el-button>
        </div>

        <el-table 
          :data="mails" 
          v-loading="mailsLoading"
          @selection-change="handleSelectionChange"
        >
          <el-table-column type="selection" width="55" />
          <el-table-column prop="subject" label="主题" />
          <el-table-column prop="sender" label="发件人" width="200" />
          <el-table-column prop="recipient" label="收件人" width="200" />
          <el-table-column prop="mail_date" label="邮件日期" width="180" :formatter="(row, col, val) => formatDateTime(val)" />
          <el-table-column prop="file_size_kb" label="大小(KB)" width="100" />
        </el-table>

        <!-- 分页 -->
        <el-pagination
          v-model:current-page="mailPagination.page"
          v-model:page-size="mailPagination.per_page"
          :total="mailPagination.total"
          layout="total, prev, pager, next"
          @current-change="loadMails"
          class="pagination"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowLeft } from '@element-plus/icons-vue'
import { getBackupDetail, getBackupMails, restoreMail } from '@/api'
import { formatDateTime } from '@/utils/format'

const route = useRoute()
const router = useRouter()

const loading = ref(false)
const mailsLoading = ref(false)
const detail = ref({})
const mails = ref([])
const selectedMails = ref([])

const mailPagination = ref({
  page: 1,
  per_page: 20,
  total: 0
})

// 加载备份详情
const loadDetail = async () => {
  loading.value = true
  try {
    const res = await getBackupDetail(route.params.id)
    detail.value = res.data
  } catch (error) {
    ElMessage.error('加载详情失败')
  } finally {
    loading.value = false
  }
}

// 加载邮件列表
const loadMails = async () => {
  mailsLoading.value = true
  try {
    const res = await getBackupMails(route.params.id, {
      page: mailPagination.value.page,
      per_page: mailPagination.value.per_page
    })
    mails.value = res.data.mails
    mailPagination.value = {
      ...mailPagination.value,
      ...res.data.pagination
    }
  } catch (error) {
    ElMessage.error('加载邮件列表失败')
  } finally {
    mailsLoading.value = false
  }
}

// 选择变化
const handleSelectionChange = (selection) => {
  selectedMails.value = selection.map(mail => mail.id)
}

// 恢复邮件
const handleRestore = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要恢复选中的 ${selectedMails.value.length} 封邮件吗？`,
      '确认恢复',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    const res = await restoreMail({
      backup_record_id: parseInt(route.params.id),
      mail_ids: selectedMails.value
    })

    ElMessage.success(res.message || '恢复成功')
    // 清空选择
    selectedMails.value = []
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('恢复失败')
    }
  }
}

onMounted(() => {
  loadDetail()
  loadMails()
})
</script>

<style scoped>
.backup-detail {
  padding: 20px;
  width: 100%;
  box-sizing: border-box;
}

.backup-detail :deep(.el-card) {
  width: 100%;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.mail-list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.pagination {
  margin-top: 20px;
  justify-content: flex-end;
}
</style>


