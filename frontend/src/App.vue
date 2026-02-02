<template>
  <div v-if="isLoginPage" class="login-page-wrapper">
    <router-view />
  </div>

  <el-container v-else class="layout-container">
    <el-aside :width="isCollapse ? '64px' : '240px'" class="sidebar">
      <div class="logo-container">
        <div class="logo-icon">
          <el-icon><Folder /></el-icon>
        </div>
        <transition name="fade">
          <span v-show="!isCollapse" class="logo-text">邮件备份系统</span>
        </transition>
      </div>

      <el-menu
        :default-active="activeMenu"
        :collapse="isCollapse"
        :collapse-transition="false"
        router
        class="sidebar-menu"
        background-color="#1f2937"
        text-color="#e5e7eb"
        active-text-color="#60a5fa"
      >
        <el-menu-item index="/">
          <el-icon><House /></el-icon>
          <template #title>首页</template>
        </el-menu-item>
        <el-menu-item index="/backup-records">
          <el-icon><Document /></el-icon>
          <template #title>备份记录</template>
        </el-menu-item>
        <el-menu-item index="/restore-records">
          <el-icon><Refresh /></el-icon>
          <template #title>恢复记录</template>
        </el-menu-item>
        <el-menu-item index="/profile">
          <el-icon><User /></el-icon>
          <template #title>个人中心</template>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header">
        <div class="header-left">
          <el-button
            :icon="isCollapse ? Expand : Fold"
            @click="toggleCollapse"
            text
            circle
            class="collapse-btn"
          />
          <el-breadcrumb separator="/" class="breadcrumb-nav">
            <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item>{{ currentPageName }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>

        <div class="header-right">
          <el-dropdown @command="handleCommand" trigger="click">
            <div class="user-info">
              <el-avatar :size="36" class="user-avatar">
                <el-icon><UserFilled /></el-icon>
              </el-avatar>
              <span class="username">{{ userInfo.username || "Admin" }}</span>
              <el-icon class="arrow-icon"><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">
                  <el-icon><User /></el-icon>
                  <span>个人中心</span>
                </el-dropdown-item>
                <el-dropdown-item command="settings">
                  <el-icon><Setting /></el-icon>
                  <span>系统设置</span>
                </el-dropdown-item>
                <el-dropdown-item divided command="logout">
                  <el-icon><SwitchButton /></el-icon>
                  <span>退出登录</span>
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed, ref, onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import {
  House,
  Document,
  Refresh,
  Folder,
  Fold,
  Expand,
  UserFilled,
  User,
  Setting,
  SwitchButton,
  ArrowDown,
} from "@element-plus/icons-vue";

const route = useRoute();
const router = useRouter();
const isCollapse = ref(false);
const userInfo = ref({});

const activeMenu = computed(() => route.path);
const isLoginPage = computed(() => route.path === "/login");

const currentPageName = computed(() => {
  if (route.path.startsWith("/backup-records/")) {
    return "备份详情";
  }
  const routeMap = {
    "/": "首页",
    "/backup-records": "备份记录",
    "/restore-records": "恢复记录",
    "/profile": "个人中心",
  };
  return routeMap[route.path] || "首页";
});

const toggleCollapse = () => {
  isCollapse.value = !isCollapse.value;
};

const handleCommand = (command) => {
  switch (command) {
    case "logout":
      handleLogout();
      break;
    case "profile":
      router.push("/profile");
      break;
    case "settings":
      ElMessage.info("系统设置功能开发中");
      break;
  }
};

const handleLogout = () => {
  ElMessageBox.confirm("确定要退出登录吗？", "提示", {
    confirmButtonText: "确定",
    cancelButtonText: "取消",
    type: "warning",
  })
    .then(() => {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      ElMessage.success("已退出");
      router.push("/login");
    })
    .catch(() => {});
};

onMounted(() => {
  const userStr = localStorage.getItem("user");
  if (userStr) {
    try {
      userInfo.value = JSON.parse(userStr);
    } catch (e) {
      console.error("解析用户信息失败", e);
    }
  }
});
</script>

<style scoped>
.layout-container {
  height: 100vh;
}

/* 侧边栏基础样式 */
.sidebar {
  background-color: #1f2937;
  transition: width 0.3s;
  position: relative;
  overflow: hidden;
}

.logo-container {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  transition: all 0.3s;
  width: 100%;
}

.logo-icon {
  width: 36px;
  height: 36px;
  background: linear-gradient(135deg, #3b82f6 0%, #60a5fa 100%);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 20px;
  flex-shrink: 0;
}

.logo-text {
  margin-left: 12px;
  font-size: 18px;
  font-weight: 600;
  color: white;
  white-space: nowrap;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.sidebar-menu {
  border: none;
  height: calc(100vh - 64px);
  overflow-y: auto;
  overflow-x: hidden;
}

/* --- 核心修复：折叠状态图标居中 --- */
:deep(.el-menu--collapse) {
  width: 64px !important;
}

:deep(.el-menu--collapse .el-menu-item) {
  margin: 4px 0 !important; /* 折叠时必须取消左右 margin */
  padding: 0 !important;
  display: flex !important;
  justify-content: center !important;
}

:deep(.el-menu--collapse .el-tooltip__trigger) {
  padding: 0 !important;
  display: flex !important;
  justify-content: center !important;
  align-items: center !important;
}

:deep(.el-menu--collapse .el-icon) {
  margin: 0 !important;
}
/* ------------------------------- */

.sidebar-menu::-webkit-scrollbar {
  width: 6px;
}

.sidebar-menu::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.2);
  border-radius: 3px;
}

/* 顶部导航栏样式 */
.header {
  background: white;
  border-bottom: 1px solid #e5e7eb;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
  height: 64px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
  flex: 1;
}

.collapse-btn {
  color: #6b7280;
  font-size: 18px;
  width: 36px;
  height: 36px;
  padding: 0;
}

.breadcrumb-nav {
  margin-left: 0;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 4px 12px;
  transition: all 0.3s;
}

.user-info:hover {
  background: #f3f4f6;
}

.user-avatar {
  background: linear-gradient(135deg, #3b82f6 0%, #60a5fa 100%);
  color: white;
}

.username {
  font-size: 14px;
  color: #374151;
  font-weight: 500;
}

.arrow-icon {
  color: #9ca3af;
  font-size: 12px;
}

.login-page-wrapper {
  width: 100vw;
  height: 100vh;
  overflow: hidden;
}

.main-content {
  background: #f9fafb;
  padding: 24px;
  min-height: calc(100vh - 64px);
  flex: 1;
  width: 100%;
  min-width: 0;
  overflow: auto;
  box-sizing: border-box;
}

/* 展开状态下的菜单项 */
:deep(.el-menu-item) {
  height: 56px;
  line-height: 56px;
  margin: 4px 12px;
  display: flex;
  align-items: center;
  border-radius: 4px;
}

:deep(.el-menu-item:hover) {
  background-color: rgba(255, 255, 255, 0.1) !important;
}

:deep(.el-menu-item.is-active) {
  background-color: rgba(96, 165, 250, 0.2) !important;
  color: #60a5fa !important;
}

/* 仅在非折叠状态下显示左侧激活条 */
:deep(.el-menu:not(.el-menu--collapse) .el-menu-item.is-active::before) {
  content: "";
  position: absolute;
  left: 0;
  top: 50%;
  transform: translateY(-50%);
  width: 3px;
  height: 20px;
  background: #60a5fa;
}

:deep(.el-breadcrumb__inner) {
  color: #6b7280;
  font-weight: 500;
}

:deep(.el-breadcrumb__inner.is-link) {
  color: #3b82f6;
}
</style>
