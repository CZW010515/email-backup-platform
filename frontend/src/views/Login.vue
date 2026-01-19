<template>
  <div class="login-page-wrapper">
    <div class="login-container">
      <!-- 左侧装饰区域 -->
      <div class="login-left">
        <div class="left-content">
          <div class="logo-container">
            <div class="logo-circle">
              <div class="chart-icon">
                <div class="chart-bars">
                  <div class="bar bar-1"></div>
                  <div class="bar bar-2"></div>
                  <div class="bar bar-3"></div>
                </div>
                <el-icon class="key-icon"><Lock /></el-icon>
              </div>
            </div>
          </div>
          <div class="brand-text">
            <div class="subtitle">PROFESSIONAL SOLUTION</div>
            <h1 class="title">邮件备份管理系统</h1>
            <div class="description">高效 · 智能 · 数据驱动</div>
          </div>
        </div>
      </div>

      <!-- 右侧登录表单 -->
      <div class="login-right">
        <div class="login-form-container">
          <h2 class="form-title">用户登录</h2>
          <el-form :model="form" @keyup.enter="onSubmit" class="login-form">
            <el-form-item>
              <el-input
                v-model="form.username"
                placeholder="请输入用户名"
                size="large"
                class="custom-input"
              >
                <template #prefix>
                  <el-icon><User /></el-icon>
                </template>
              </el-input>
            </el-form-item>
            <el-form-item>
              <el-input
                v-model="form.password"
                type="password"
                placeholder="请输入密码"
                show-password
                size="large"
                class="custom-input"
              >
                <template #prefix>
                  <el-icon><Lock /></el-icon>
                </template>
              </el-input>
            </el-form-item>
            <el-form-item>
              <el-button
                type="primary"
                :loading="loading"
                @click="onSubmit"
                class="login-button"
                size="large"
              >
                登录
              </el-button>
            </el-form-item>
          </el-form>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import { login } from '@/api'

const router = useRouter()
const loading = ref(false)
const form = ref({
  username: '',
  password: ''
})

const onSubmit = async () => {
  if (!form.value.username || !form.value.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    const res = await login({
      username: form.value.username,
      password: form.value.password
    })
    localStorage.setItem('token', res.data.token)
    localStorage.setItem('user', JSON.stringify(res.data.user))
    ElMessage.success('登录成功')
    router.push('/backup-records')
  } catch (e) {
    // 错误提示已在拦截器内处理
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page-wrapper {
  width: 100vw;
  height: 100vh;
  display: flex;
  padding: 0;
  margin: 0;
  overflow: hidden;
}

.login-container {
  display: flex;
  width: 100%;
  height: 100%;
  overflow: hidden;
}

/* 左侧装饰区域 */
.login-left {
  width: 50%;
  background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%);
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}

.login-left::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-image: 
    linear-gradient(rgba(255, 255, 255, 0.03) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.03) 1px, transparent 1px);
  background-size: 40px 40px;
  opacity: 0.5;
}

.left-content {
  position: relative;
  z-index: 1;
  text-align: center;
  color: white;
  padding: 40px;
}

.logo-container {
  margin-bottom: 60px;
}

.logo-circle {
  width: 200px;
  height: 200px;
  margin: 0 auto;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  backdrop-filter: blur(10px);
  border: 2px solid rgba(255, 255, 255, 0.2);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
}

.chart-icon {
  position: relative;
  width: 120px;
  height: 120px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.chart-bars {
  display: flex;
  align-items: flex-end;
  gap: 12px;
  height: 80px;
}

.bar {
  width: 20px;
  border-radius: 4px 4px 0 0;
  animation: growBar 1.2s ease-out;
}

.bar-1 {
  height: 50px;
  background: linear-gradient(180deg, #f97316 0%, #ea580c 100%);
  animation-delay: 0.1s;
}

.bar-2 {
  height: 70px;
  background: linear-gradient(180deg, #22c55e 0%, #16a34a 100%);
  animation-delay: 0.3s;
}

.bar-3 {
  height: 60px;
  background: linear-gradient(180deg, #3b82f6 0%, #2563eb 100%);
  animation-delay: 0.5s;
}

.key-icon {
  position: absolute;
  bottom: 0;
  right: -10px;
  font-size: 32px;
  color: #60a5fa;
  animation: float 3s ease-in-out infinite;
}

@keyframes growBar {
  from {
    height: 0;
  }
}

@keyframes float {
  0%, 100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-10px);
  }
}

.brand-text {
  animation: fadeInUp 0.8s ease-out;
}

.subtitle {
  font-size: 14px;
  letter-spacing: 4px;
  opacity: 0.9;
  margin-bottom: 20px;
  font-weight: 300;
}

.title {
  font-size: 42px;
  font-weight: 600;
  margin: 0 0 20px 0;
  letter-spacing: 2px;
  text-shadow: 0 2px 10px rgba(0, 0, 0, 0.2);
}

.description {
  font-size: 16px;
  opacity: 0.8;
  letter-spacing: 2px;
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(30px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 右侧登录表单 */
.login-right {
  width: 50%;
  background: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 60px;
}

.login-form-container {
  width: 100%;
  max-width: 420px;
}

.form-title {
  font-size: 28px;
  font-weight: 600;
  color: #1f2937;
  margin-bottom: 40px;
  text-align: center;
}

.login-form {
  width: 100%;
}

.login-form :deep(.el-form-item) {
  margin-bottom: 24px;
}

.custom-input {
  width: 100%;
}

.custom-input :deep(.el-input__wrapper) {
  border-radius: 6px;
  border: 1px solid #d1d5db;
  background-color: #ffffff;
  box-shadow: none;
  transition: all 0.3s;
  padding: 0 12px;
}

.custom-input :deep(.el-input__wrapper:hover) {
  border-color: #9ca3af;
}

.custom-input :deep(.el-input__wrapper.is-focus) {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

.custom-input :deep(.el-input__inner) {
  color: #1f2937;
}

.custom-input :deep(.el-input__inner::placeholder) {
  color: #9ca3af;
}

.custom-input :deep(.el-input__prefix) {
  color: #9ca3af;
  margin-left: 0;
  margin-right: 8px;
}

.custom-input :deep(.el-select__wrapper) {
  border-radius: 6px;
  border: 1px solid #d1d5db;
  background-color: #ffffff;
  box-shadow: none;
  transition: all 0.3s;
  padding: 0 12px;
}

.custom-input :deep(.el-select__wrapper:hover) {
  border-color: #9ca3af;
}

.custom-input :deep(.el-select__wrapper.is-focused) {
  border-color: #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

.custom-input :deep(.el-select__placeholder) {
  color: #9ca3af;
}

.login-button {
  width: 100%;
  height: 48px;
  border-radius: 8px;
  font-size: 16px;
  font-weight: 500;
  background: linear-gradient(135deg, #f97316 0%, #ea580c 100%);
  border: none;
  transition: all 0.3s;
}

.login-button:hover {
  background: linear-gradient(135deg, #ea580c 0%, #dc2626 100%);
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(249, 115, 22, 0.4);
}

.login-button:active {
  transform: translateY(0);
}
</style>



