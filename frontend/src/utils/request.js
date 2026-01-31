import axios from 'axios'
import { ElMessage } from 'element-plus'

const request = axios.create({
  baseURL: '/api',  // 通过vite proxy代理到后端
  timeout: 10000
})

// 请求拦截器
request.interceptors.request.use(
  config => {
    // 只有POST/PUT/PATCH请求才设置Content-Type
    if (config.method === 'post' || config.method === 'put' || config.method === 'patch') {
      config.headers['Content-Type'] = 'application/json'
    }
    
    // 添加token
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  error => {
    return Promise.reject(error)
  }
)


// 响应拦截器
request.interceptors.response.use(
  response => {
    const res = response.data
    // 如果返回的状态码不是200，说明有错误
    if (res.code !== 200) {
      if (res.code === 401) {
        localStorage.removeItem('token')
        localStorage.removeItem('user')
      }
      ElMessage.error(res.message || '请求失败')
      return Promise.reject(new Error(res.message || '请求失败'))
    }
    return res
  },
  error => {
    // 处理 HTTP 错误状态码（如 401, 400, 500 等）
    if (error.response) {
      // 服务器返回了响应，但状态码不在 2xx 范围内
      const res = error.response.data
      
      // 尝试从响应数据中获取错误信息
      let errorMessage = '请求失败'
      
      if (res && typeof res === 'object') {
        // 如果后端返回了标准格式 { code, message, data }
        errorMessage = res.message || errorMessage
      } else if (typeof res === 'string') {
        // 如果后端直接返回字符串
        errorMessage = res
      }
      
      // 处理 401 未授权错误
      if (error.response.status === 401) {
        localStorage.removeItem('token')
        localStorage.removeItem('user')
        // 如果是登录页面，不需要跳转
        if (!window.location.pathname.includes('/login')) {
          // 可以在这里添加跳转到登录页的逻辑
        }
      }
      
      ElMessage.error(errorMessage)
      return Promise.reject(new Error(errorMessage))
    } else if (error.request) {
      // 请求已发出，但没有收到响应
      ElMessage.error('网络错误，请检查网络连接')
      return Promise.reject(new Error('网络错误，请检查网络连接'))
    } else {
      // 请求配置出错
      ElMessage.error(error.message || '请求配置错误')
      return Promise.reject(error)
    }
  }
)

export default request

