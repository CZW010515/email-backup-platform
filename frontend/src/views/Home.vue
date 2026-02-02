<template>
  <div class="home-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>数据概览</span>
        </div>
      </template>

      <div v-loading="loading" class="dashboard-content">
        <!-- 统计卡片 -->
        <div class="stat-cards">
          <el-card shadow="hover" class="stat-card">
            <div class="stat-inner">
              <div class="stat-icon backup">
                <el-icon :size="28"><Document /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ stats.backup?.total_count ?? 0 }}</div>
                <div class="stat-label">备份总数</div>
              </div>
            </div>
          </el-card>
          <el-card shadow="hover" class="stat-card">
            <div class="stat-inner">
              <div class="stat-icon mail">
                <el-icon :size="28"><Message /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ stats.backup?.total_mail_count ?? 0 }}</div>
                <div class="stat-label">邮件总数</div>
              </div>
            </div>
          </el-card>
          <el-card shadow="hover" class="stat-card">
            <div class="stat-inner">
              <div class="stat-icon size">
                <el-icon :size="28"><FolderOpened /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ stats.backup?.total_size_mb ?? 0 }} MB</div>
                <div class="stat-label">备份总容量</div>
              </div>
            </div>
          </el-card>
          <el-card shadow="hover" class="stat-card">
            <div class="stat-inner">
              <div class="stat-icon restore">
                <el-icon :size="28"><Refresh /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ stats.restore?.total_count ?? 0 }}</div>
                <div class="stat-label">恢复次数</div>
              </div>
            </div>
          </el-card>
        </div>

        <!-- 图表区域 -->
        <div class="charts-row two-cols">
          <el-card shadow="never" class="chart-card">
            <template #header>备份趋势（近 30 天）</template>
            <div ref="backupTrendRef" class="chart"></div>
          </el-card>
          <el-card shadow="never" class="chart-card">
            <template #header>恢复趋势（近 30 天）</template>
            <div ref="restoreTrendRef" class="chart"></div>
          </el-card>
        </div>
        <div class="charts-row two-cols">
          <el-card shadow="never" class="chart-card">
            <template #header>备份状态分布</template>
            <div ref="backupStatusRef" class="chart"></div>
          </el-card>
          <el-card shadow="never" class="chart-card">
            <template #header>恢复状态分布</template>
            <div ref="restoreStatusRef" class="chart"></div>
          </el-card>
        </div>
        <div class="charts-row">
          <el-card shadow="never" class="chart-card">
            <template #header>加密方式分布</template>
            <div ref="encryptionRef" class="chart"></div>
          </el-card>
          <el-card shadow="never" class="chart-card">
            <template #header>备份容量趋势（近 30 天）</template>
            <div ref="sizeTrendRef" class="chart"></div>
          </el-card>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { ElMessage } from 'element-plus'
import { Document, Message, FolderOpened, Refresh } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { getDashboardStats } from '@/api'

const loading = ref(true)
const stats = ref({ backup: null, restore: null })

const backupTrendRef = ref(null)
const restoreTrendRef = ref(null)
const backupStatusRef = ref(null)
const restoreStatusRef = ref(null)
const encryptionRef = ref(null)
const sizeTrendRef = ref(null)

let chartBackupTrend = null
let chartRestoreTrend = null
let chartBackupStatus = null
let chartRestoreStatus = null
let chartEncryption = null
let chartSizeTrend = null

const initCharts = () => {
  const b = stats.value.backup
  const r = stats.value.restore
  if (!b) return

  // 备份趋势（近30天）：柱状图 备份次数 + 折线 邮件量
  if (backupTrendRef.value) {
    if (chartBackupTrend) chartBackupTrend.dispose()
    chartBackupTrend = echarts.init(backupTrendRef.value)
    const dates = (b.by_date || []).map((d) => d.date.slice(5))
    const counts = (b.by_date || []).map((d) => d.count)
    const mailCounts = (b.by_date || []).map((d) => d.mail_count)
    chartBackupTrend.setOption({
      tooltip: { trigger: 'axis' },
      legend: { data: ['备份次数', '邮件数量'], bottom: 0 },
      grid: { left: '3%', right: '4%', bottom: '15%', top: 10, containLabel: true },
      xAxis: { type: 'category', data: dates, axisLabel: { rotate: 30 } },
      yAxis: [
        { type: 'value', name: '备份次数' },
        { type: 'value', name: '邮件数量' }
      ],
      series: [
        { name: '备份次数', type: 'bar', data: counts, itemStyle: { color: '#60a5fa' } },
        { name: '邮件数量', type: 'line', yAxisIndex: 1, data: mailCounts, itemStyle: { color: '#34d399' } }
      ]
    })
  }

  // 恢复趋势（近30天）：柱状图 恢复次数 + 折线 邮件数量
  if (restoreTrendRef.value && r) {
    if (chartRestoreTrend) chartRestoreTrend.dispose()
    chartRestoreTrend = echarts.init(restoreTrendRef.value)
    const dates = (r.by_date || []).map((d) => d.date.slice(5))
    const counts = (r.by_date || []).map((d) => d.count)
    const mailCounts = (r.by_date || []).map((d) => d.mail_count ?? 0)
    chartRestoreTrend.setOption({
      tooltip: { trigger: 'axis' },
      legend: { data: ['恢复次数', '邮件数量'], bottom: 0 },
      grid: { left: '3%', right: '4%', bottom: '15%', top: 10, containLabel: true },
      xAxis: { type: 'category', data: dates, axisLabel: { rotate: 30 } },
      yAxis: [
        { type: 'value', name: '恢复次数' },
        { type: 'value', name: '邮件数量' }
      ],
      series: [
        { name: '恢复次数', type: 'bar', data: counts, itemStyle: { color: '#fbbf24' } },
        { name: '邮件数量', type: 'line', yAxisIndex: 1, data: mailCounts, itemStyle: { color: '#34d399' } }
      ]
    })
  } else if (restoreTrendRef.value) {
    if (chartRestoreTrend) chartRestoreTrend.dispose()
    chartRestoreTrend = echarts.init(restoreTrendRef.value)
    chartRestoreTrend.setOption({
      title: { text: '暂无数据', left: 'center', top: 'center', textStyle: { color: '#9ca3af', fontSize: 14 } }
    })
  }

  // 备份状态：饼图
  if (backupStatusRef.value) {
    if (chartBackupStatus) chartBackupStatus.dispose()
    chartBackupStatus = echarts.init(backupStatusRef.value)
    chartBackupStatus.setOption({
      tooltip: { trigger: 'item' },
      legend: { orient: 'vertical', right: 10, top: 'center' },
      series: [{
        type: 'pie',
        radius: ['40%', '65%'],
        center: ['40%', '50%'],
        data: [
          { value: b.success_count || 0, name: '成功', itemStyle: { color: '#34d399' } },
          { value: b.failed_count || 0, name: '失败', itemStyle: { color: '#f87171' } }
        ],
        label: { show: true }
      }]
    })
  }

  // 恢复状态：饼图
  if (restoreStatusRef.value && r) {
    if (chartRestoreStatus) chartRestoreStatus.dispose()
    chartRestoreStatus = echarts.init(restoreStatusRef.value)
    chartRestoreStatus.setOption({
      tooltip: { trigger: 'item' },
      legend: { orient: 'vertical', right: 10, top: 'center' },
      series: [{
        type: 'pie',
        radius: ['40%', '65%'],
        center: ['40%', '50%'],
        data: [
          { value: r.success_count || 0, name: '成功', itemStyle: { color: '#34d399' } },
          { value: r.failed_count || 0, name: '失败', itemStyle: { color: '#f87171' } }
        ],
        label: { show: true }
      }]
    })
  }

  // 加密方式：饼图
  if (encryptionRef.value && (b.by_encryption || []).length) {
    if (chartEncryption) chartEncryption.dispose()
    chartEncryption = echarts.init(encryptionRef.value)
    const colors = ['#60a5fa', '#34d399', '#a78bfa', '#fbbf24']
    chartEncryption.setOption({
      tooltip: { trigger: 'item' },
      legend: { orient: 'vertical', right: 10, top: 'center' },
      series: [{
        type: 'pie',
        radius: ['40%', '65%'],
        center: ['40%', '50%'],
        data: (b.by_encryption || []).map((item, i) => ({
          value: item.value,
          name: item.name,
          itemStyle: { color: colors[i % colors.length] }
        })),
        label: { show: true }
      }]
    })
  } else if (encryptionRef.value) {
    if (chartEncryption) chartEncryption.dispose()
    chartEncryption = echarts.init(encryptionRef.value)
    chartEncryption.setOption({
      title: { text: '暂无数据', left: 'center', top: 'center', textStyle: { color: '#9ca3af', fontSize: 14 } }
    })
  }

  // 备份容量趋势：折线图
  if (sizeTrendRef.value) {
    if (chartSizeTrend) chartSizeTrend.dispose()
    chartSizeTrend = echarts.init(sizeTrendRef.value)
    const dates = (b.by_date || []).map((d) => d.date.slice(5))
    const sizeMb = (b.by_date || []).map((d) => d.backup_size_mb)
    chartSizeTrend.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left: '3%', right: '4%', bottom: '12%', top: 10, containLabel: true },
      xAxis: { type: 'category', data: dates, axisLabel: { rotate: 30 } },
      yAxis: { type: 'value', name: 'MB' },
      series: [{ name: '备份容量(MB)', type: 'line', smooth: true, data: sizeMb, itemStyle: { color: '#a78bfa' }, areaStyle: { opacity: 0.3 } }]
    })
  }
}

const loadStats = async () => {
  loading.value = true
  try {
    const res = await getDashboardStats()
    stats.value = res.data
    loading.value = false
    setTimeout(() => initCharts(), 100)
  } catch (e) {
    loading.value = false
    ElMessage.error('加载仪表盘数据失败')
  }
}

const handleResize = () => {
  chartBackupTrend?.resize()
  chartRestoreTrend?.resize()
  chartBackupStatus?.resize()
  chartRestoreStatus?.resize()
  chartEncryption?.resize()
  chartSizeTrend?.resize()
}

onMounted(() => {
  loadStats()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  chartBackupTrend?.dispose()
  chartRestoreTrend?.dispose()
  chartBackupStatus?.dispose()
  chartRestoreStatus?.dispose()
  chartEncryption?.dispose()
  chartSizeTrend?.dispose()
})
</script>

<style scoped>
.home-page {
  padding: 20px;
  width: 100%;
  box-sizing: border-box;
}

.home-page :deep(.el-card) {
  width: 100%;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.dashboard-content {
  min-height: 200px;
}

.stat-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
  margin-bottom: 24px;
}

.stat-card {
  border-radius: 8px;
}

.stat-inner {
  display: flex;
  align-items: center;
  gap: 16px;
}

.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}

.stat-icon.backup {
  background: linear-gradient(135deg, #3b82f6 0%, #60a5fa 100%);
}

.stat-icon.mail {
  background: linear-gradient(135deg, #10b981 0%, #34d399 100%);
}

.stat-icon.size {
  background: linear-gradient(135deg, #8b5cf6 0%, #a78bfa 100%);
}

.stat-icon.restore {
  background: linear-gradient(135deg, #f59e0b 0%, #fbbf24 100%);
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: #1f2937;
}

.stat-label {
  font-size: 14px;
  color: #6b7280;
  margin-top: 4px;
}

.charts-row {
  display: grid;
  gap: 20px;
  margin-bottom: 20px;
}

.charts-row.wide {
  grid-template-columns: 1fr;
}

.charts-row.two-cols {
  grid-template-columns: 1fr 1fr;
}

.charts-row:not(.wide):not(.two-cols) {
  grid-template-columns: 1fr 1fr;
}

.chart-card {
  border-radius: 8px;
}

.chart {
  height: 280px;
  width: 100%;
}

@media (max-width: 1200px) {
  .stat-cards {
    grid-template-columns: repeat(2, 1fr);
  }

  .charts-row.two-cols,
  .charts-row:not(.wide):not(.two-cols) {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .stat-cards {
    grid-template-columns: 1fr;
  }
}
</style>
