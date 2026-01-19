<template>
  <div class="login-page-wrapper">
    <div class="login-container">
      <!-- 左侧装饰区域 -->
      <div class="login-left">
        <div class="left-content">
          <div class="logo-container">
            <div class="logo-circle" aria-label="系统Logo">
              <div class="chart-icon">
                <div class="chart-bars" aria-hidden="true">
                  <div class="bar bar-1"></div>
                  <div class="bar bar-2"></div>
                  <div class="bar bar-3"></div>
                </div>
                <el-icon class="key-icon" aria-hidden="true"><Lock /></el-icon>
              </div>
            </div>
          </div>
          <div class="brand-text">
            <div class="subtitle" aria-label="专业解决方案">PROFESSIONAL SOLUTION</div>
            <h1 class="title">邮件备份管理系统</h1>
            <div class="description">高效 · 智能 · 数据驱动</div>
          </div>
        </div>
        <!-- 装饰性背景元素 -->
        <div class="left-decoration" aria-hidden="true">
          <div class="decoration-circle circle-1"></div>
          <div class="decoration-circle circle-2"></div>
        </div>
      </div>

      <!-- 右侧登录表单 -->
      <div class="login-right">
        <div class="login-form-container">
          <div class="form-header">
            <h2 class="form-title">用户登录</h2>
            <p class="form-subtitle">欢迎回来，请登录您的账户</p>
          </div>
          <el-form 
            ref="formRef"
            :model="form" 
            :rules="rules"
            @submit.prevent="onSubmit"
            class="login-form"
            :validate-on-rule-change="false"
          >
            <el-form-item prop="username">
              <el-input
                v-model="form.username"
                placeholder="请输入用户名"
                size="large"
                class="custom-input"
                autocomplete="username"
                clearable
                @clear="handleClear('username')"
              >
                <template #prefix>
                  <el-icon class="input-icon"><User /></el-icon>
                </template>
              </el-input>
            </el-form-item>
            <el-form-item prop="password">
              <el-input
                v-model="form.password"
                type="password"
                placeholder="请输入密码"
                show-password
                size="large"
                class="custom-input"
                autocomplete="current-password"
              >
                <template #prefix>
                  <el-icon class="input-icon"><Lock /></el-icon>
                </template>
              </el-input>
            </el-form-item>
            <el-form-item class="form-actions">
              <el-button
                type="primary"
                :loading="loading"
                @click.prevent="onSubmit"
                native-type="submit"
                class="login-button"
                size="large"
                :disabled="loading"
              >
                <span v-if="!loading">登录</span>
                <span v-else>登录中...</span>
              </el-button>
            </el-form-item>
          </el-form>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import { login } from '@/api'

const router = useRouter()
const formRef = ref(null)
const loading = ref(false)
const form = ref({
  username: '',
  password: ''
})

// 表单校验规则 - 最佳实践：清晰的错误提示
const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 2, max: 50, message: '用户名长度为2-50个字符', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 100, message: '密码长度为6-100个字符', trigger: 'blur' }
  ]
}

// 清除输入
const handleClear = (field) => {
  form.value[field] = ''
  // 清除后重新校验
  if (formRef.value) {
    formRef.value.validateField(field)
  }
}

// 登录提交
const onSubmit = async () => {
  // 防止重复提交
  if (loading.value) return
  if (!formRef.value) return
  
  // 表单校验
  try {
    await formRef.value.validate()
  } catch (error) {
    // 校验失败，不执行登录
    // Element Plus 会自动显示错误提示
    return
  }
  
  loading.value = true
  try {
    const res = await login({
      username: form.value.username.trim(),
      password: form.value.password
    })
    localStorage.setItem('token', res.data.token)
    localStorage.setItem('user', JSON.stringify(res.data.user))
    
    // 成功提示
    ElMessage.success({
      message: '登录成功',
      duration: 1500,
      showClose: true
    })
    
    // 延迟跳转，让用户看到成功提示
    setTimeout(() => {
      router.push('/backup-records')
    }, 300)
  } catch (e) {
    // 错误提示已在拦截器内处理
    // 登录失败后清除密码字段
    form.value.password = ''
    if (formRef.value) {
      formRef.value.validateField('password')
    }
  } finally {
    loading.value = false
  }
}

// 页面加载时，尝试获取记住的用户名（可选功能）
onMounted(() => {
  const rememberedUsername = localStorage.getItem('rememberedUsername')
  if (rememberedUsername) {
    form.value.username = rememberedUsername
  }
})
</script>

<style scoped>
/* 最佳实践：使用CSS变量和统一的间距系统 */
.login-page-wrapper {
  width: 100vw;
  height: 100vh;
  display: flex;
  padding: 0;
  margin: 0;
  overflow: hidden;
  position: relative;
}

.login-container {
  display: flex;
  width: 100%;
  height: 100%;
  overflow: hidden;
  position: relative;
}

/* 左侧装饰区域 - 优化视觉层次 */
.login-left {
  width: 50%;
  background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%);
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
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
  animation: gridMove 20s linear infinite;
}

@keyframes gridMove {
  0% {
    transform: translate(0, 0);
  }
  100% {
    transform: translate(40px, 40px);
  }
}

/* 装饰性圆圈 */
.left-decoration {
  position: absolute;
  width: 100%;
  height: 100%;
  pointer-events: none;
  overflow: hidden;
}

.decoration-circle {
  position: absolute;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.05);
  animation: float 6s ease-in-out infinite;
}

.circle-1 {
  width: 300px;
  height: 300px;
  top: -100px;
  right: -100px;
  animation-delay: 0s;
}

.circle-2 {
  width: 200px;
  height: 200px;
  bottom: -50px;
  left: -50px;
  animation-delay: 3s;
}

.left-content {
  position: relative;
  z-index: 1;
  text-align: center;
  color: white;
  padding: 40px;
  max-width: 500px;
}

.logo-container {
  margin-bottom: 48px;
  animation: fadeInDown 0.8s ease-out;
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
  -webkit-backdrop-filter: blur(10px);
  border: 2px solid rgba(255, 255, 255, 0.2);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
  transition: transform 0.3s ease;
}

.logo-circle:hover {
  transform: scale(1.05);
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
  animation: fadeInUp 0.8s ease-out 0.2s both;
}

.subtitle {
  font-size: 13px;
  letter-spacing: 4px;
  opacity: 0.9;
  margin-bottom: 16px;
  font-weight: 400;
  text-transform: uppercase;
}

.title {
  font-size: 40px;
  font-weight: 700;
  margin: 0 0 16px 0;
  letter-spacing: 1px;
  text-shadow: 0 2px 10px rgba(0, 0, 0, 0.2);
  line-height: 1.2;
}

.description {
  font-size: 15px;
  opacity: 0.85;
  letter-spacing: 1px;
  font-weight: 300;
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

@keyframes fadeInDown {
  from {
    opacity: 0;
    transform: translateY(-30px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 右侧登录表单 - 最佳实践：优化的视觉层次 */
.login-right {
  width: 50%;
  background: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 48px;
  position: relative;
  overflow-y: auto;
}

.login-form-container {
  width: 100%;
  max-width: 400px;
  animation: fadeInRight 0.6s ease-out;
}

@keyframes fadeInRight {
  from {
    opacity: 0;
    transform: translateX(30px);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}

.form-header {
  text-align: center;
  margin-bottom: 32px;
}

.form-title {
  font-size: 28px;
  font-weight: 700;
  color: #111827;
  margin: 0 0 8px 0;
  letter-spacing: -0.5px;
}

.form-subtitle {
  font-size: 14px;
  color: #6b7280;
  margin: 0;
  font-weight: 400;
}

.login-form {
  width: 100%;
}

.login-form :deep(.el-form-item) {
  margin-bottom: 20px;
}

.login-form :deep(.el-form-item__error) {
  color: #ef4444;
  font-size: 12px;
  padding-top: 6px;
  margin-left: 0;
  line-height: 1.4;
}

.form-actions {
  margin-top: 8px;
  margin-bottom: 0;
}

.custom-input {
  width: 100%;
}

/* 输入框样式 - 最佳实践：清晰的视觉反馈 */
.custom-input {
  width: 100%;
}

.custom-input :deep(.el-input__wrapper) {
  border-radius: 8px;
  border: 1px solid #e5e7eb;
  background-color: #f9fafb;
  box-shadow: none;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  padding: 0 16px;
  height: 48px;
}

.custom-input :deep(.el-input__wrapper:hover) {
  border-color: #d1d5db;
  background-color: #ffffff;
}

.custom-input :deep(.el-input__wrapper.is-focus) {
  border-color: #3b82f6;
  background-color: #ffffff;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
  transform: translateY(-1px);
}

.custom-input :deep(.el-input__inner) {
  color: #111827;
  font-size: 15px;
  height: 46px;
  line-height: 46px;
}

.custom-input :deep(.el-input__inner::placeholder) {
  color: #9ca3af;
  font-size: 15px;
}

.input-icon {
  color: #9ca3af;
  font-size: 18px;
  transition: color 0.2s;
}

.custom-input :deep(.el-input__wrapper.is-focus) .input-icon {
  color: #3b82f6;
}

.custom-input :deep(.el-input__prefix) {
  margin-left: 0;
  margin-right: 12px;
}

.custom-input :deep(.el-input__suffix) {
  margin-right: 0;
}

.custom-input :deep(.el-select__wrapper) {
  border-radius: 6px;
  border: 1px solid #d1d5db;
  background-color: #f3f4f6;
  box-shadow: none;
  transition: all 0.3s;
  padding: 0 12px;
}

.custom-input :deep(.el-select__wrapper:hover) {
  border-color: #9ca3af;
}

.custom-input :deep(.el-select__wrapper.is-focused) {
  border-color: #3b82f6;
  background-color: #ffffff;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

.custom-input :deep(.el-select__placeholder) {
  color: #9ca3af;
}

/* 登录按钮 - 最佳实践：清晰的交互状态 */
.login-button {
  width: 100%;
  height: 48px;
  border-radius: 8px;
  font-size: 15px;
  font-weight: 600;
  background: linear-gradient(135deg, #f97316 0%, #ea580c 100%);
  border: none;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
  letter-spacing: 0.5px;
  box-shadow: 0 2px 8px rgba(249, 115, 22, 0.25);
}

.login-button:not(:disabled):hover {
  background: linear-gradient(135deg, #ea580c 0%, #dc2626 100%);
  transform: translateY(-2px);
  box-shadow: 0 4px 16px rgba(249, 115, 22, 0.4);
}

.login-button:not(:disabled):active {
  transform: translateY(0);
  box-shadow: 0 2px 8px rgba(249, 115, 22, 0.3);
}

.login-button:disabled {
  opacity: 0.7;
  cursor: not-allowed;
  transform: none;
}

/* 响应式设计 - 最佳实践 */
@media (max-width: 1024px) {
  .login-container {
    flex-direction: column;
  }
  
  .login-left {
    width: 100%;
    height: 40vh;
    min-height: 300px;
  }
  
  .login-right {
    width: 100%;
    height: 60vh;
    padding: 32px 24px;
  }
  
  .logo-circle {
    width: 150px;
    height: 150px;
  }
  
  .title {
    font-size: 32px;
  }
}

@media (max-width: 768px) {
  .login-left {
    height: 35vh;
    min-height: 250px;
  }
  
  .login-right {
    height: 65vh;
    padding: 24px 20px;
  }
  
  .form-title {
    font-size: 24px;
  }
  
  .title {
    font-size: 28px;
  }
  
  .logo-circle {
    width: 120px;
    height: 120px;
  }
}
</style>



