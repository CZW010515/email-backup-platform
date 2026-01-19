<template>
  <el-container>
    <el-header>
      <div class="header-content">
        <h2>邮件备份管理系统</h2>
        <el-menu
          mode="horizontal"
          :default-active="activeMenu"
          router
          class="header-menu"
        >
          <el-menu-item index="/backup-records">
            <el-icon><Document /></el-icon>
            <span>备份记录</span>
          </el-menu-item>
          <el-menu-item index="/restore-records">
            <el-icon><Refresh /></el-icon>
            <span>恢复记录</span>
          </el-menu-item>
        </el-menu>
      </div>
    </el-header>
    <el-main>
      <router-view />
    </el-main>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { Document, Refresh } from '@element-plus/icons-vue'

const route = useRoute()
const activeMenu = computed(() => route.path)
</script>

<style scoped>
.header-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 100%;
}

.header-content h2 {
  margin: 0;
  color: #409eff;
}

.header-menu {
  border-bottom: none;
}
</style>

