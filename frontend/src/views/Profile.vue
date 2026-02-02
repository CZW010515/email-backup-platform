<template>
  <div class="profile-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>个人中心</span>
        </div>
      </template>

      <div v-loading="loading" class="profile-content">
        <!-- 基本信息 -->
        <el-card shadow="never" class="section-card">
          <template #header>
            <span>基本信息</span>
          </template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="用户名">{{ user.username }}</el-descriptions-item>
            <el-descriptions-item label="角色">
              <el-tag :type="user.role === 'admin' ? 'danger' : 'info'" size="small">
                {{ user.role === 'admin' ? '管理员' : '普通用户' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="注册时间">{{ formatDateTime(user.created_at) }}</el-descriptions-item>
          </el-descriptions>
          <el-divider />
          <el-form
            ref="profileFormRef"
            :model="profileForm"
            :rules="profileRules"
            label-width="80px"
            class="profile-form"
            @submit.prevent="handleUpdateProfile"
          >
            <el-form-item label="新用户名" prop="username">
              <el-input
                v-model="profileForm.username"
                placeholder="请输入新用户名（2～50 个字符）"
                clearable
                maxlength="50"
                show-word-limit
                style="max-width: 320px"
              />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="profileSaving" @click="handleUpdateProfile">
                保存修改
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>

        <!-- 修改密码 -->
        <el-card shadow="never" class="section-card">
          <template #header>
            <span>修改密码</span>
          </template>
          <el-form
            ref="passwordFormRef"
            :model="passwordForm"
            :rules="passwordRules"
            label-width="100px"
            class="profile-form"
            @submit.prevent="handleChangePassword"
          >
            <el-form-item label="当前密码" prop="old_password">
              <el-input
                v-model="passwordForm.old_password"
                type="password"
                placeholder="请输入当前密码"
                show-password
                autocomplete="off"
                style="max-width: 320px"
              />
            </el-form-item>
            <el-form-item label="新密码" prop="new_password">
              <el-input
                v-model="passwordForm.new_password"
                type="password"
                placeholder="请输入新密码（至少 6 位）"
                show-password
                autocomplete="new-password"
                style="max-width: 320px"
              />
            </el-form-item>
            <el-form-item label="确认新密码" prop="confirm_password">
              <el-input
                v-model="passwordForm.confirm_password"
                type="password"
                placeholder="请再次输入新密码"
                show-password
                autocomplete="new-password"
                style="max-width: 320px"
              />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="passwordSaving" @click="handleChangePassword">
                修改密码
              </el-button>
              <el-button @click="resetPasswordForm">重置</el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getCurrentUser, updateProfile, changePassword } from '@/api'
import { formatDateTime } from '@/utils/format'

const router = useRouter()
const loading = ref(false)
const user = ref({
  username: '',
  role: '',
  created_at: ''
})

const profileFormRef = ref(null)
const profileSaving = ref(false)
const profileForm = reactive({
  username: ''
})
const profileRules = {
  username: [
    { required: true, message: '请输入新用户名', trigger: 'blur' },
    { min: 2, max: 50, message: '用户名长度需在 2～50 个字符之间', trigger: 'blur' }
  ]
}

const passwordFormRef = ref(null)
const passwordSaving = ref(false)
const passwordForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: ''
})
const validateConfirmPassword = (rule, value, callback) => {
  if (value !== passwordForm.new_password) {
    callback(new Error('两次输入的新密码不一致'))
  } else {
    callback()
  }
}
const passwordRules = {
  old_password: [{ required: true, message: '请输入当前密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '新密码至少 6 位', trigger: 'blur' }
  ],
  confirm_password: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' }
  ]
}

const loadUser = async () => {
  loading.value = true
  try {
    const res = await getCurrentUser()
    user.value = res.data
    profileForm.username = res.data.username || ''
  } catch (e) {
    ElMessage.error('获取用户信息失败')
  } finally {
    loading.value = false
  }
}

const handleUpdateProfile = async () => {
  if (!profileFormRef.value) return
  await profileFormRef.value.validate(async (valid) => {
    if (!valid) return
    if (profileForm.username === user.value.username) {
      ElMessage.info('用户名未修改')
      return
    }
    profileSaving.value = true
    try {
      const res = await updateProfile({ username: profileForm.username })
      user.value = res.data
      ElMessage.success('修改成功')
      // 更新本地存储的用户名，供头部显示
      const userStr = localStorage.getItem('user')
      if (userStr) {
        try {
          const u = JSON.parse(userStr)
          u.username = res.data.username
          localStorage.setItem('user', JSON.stringify(u))
        } catch (e) {}
      }
    } catch (e) {
      // 错误已在 request 拦截器中提示
    } finally {
      profileSaving.value = false
    }
  })
}

const handleChangePassword = async () => {
  if (!passwordFormRef.value) return
  await passwordFormRef.value.validate(async (valid) => {
    if (!valid) return
    passwordSaving.value = true
    try {
      await changePassword({
        old_password: passwordForm.old_password,
        new_password: passwordForm.new_password
      })
      ElMessage.success('密码已修改，请重新登录')
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      router.push('/login')
    } catch (e) {
      // 错误已在 request 拦截器中提示
    } finally {
      passwordSaving.value = false
    }
  })
}

const resetPasswordForm = () => {
  passwordForm.old_password = ''
  passwordForm.new_password = ''
  passwordForm.confirm_password = ''
  passwordFormRef.value?.clearValidate()
}

onMounted(() => {
  loadUser()
})
</script>

<style scoped>
.profile-page {
  padding: 20px;
  width: 100%;
  box-sizing: border-box;
}

.profile-page :deep(.el-card) {
  width: 100%;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.profile-content {
  min-height: 200px;
}

.section-card {
  margin-bottom: 24px;
}

.section-card:last-child {
  margin-bottom: 0;
}

.profile-form {
  max-width: 480px;
}
</style>
