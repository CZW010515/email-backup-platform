import request from '@/utils/request'

// 备份记录相关API
export const getBackupRecords = (params) => {
  return request({
    url: '/backup-records',
    method: 'get',
    params
  })
}

export const getBackupDetail = (id) => {
  return request({
    url: `/backup-records/${id}`,
    method: 'get'
  })
}

export const getBackupMails = (id, params) => {
  return request({
    url: `/backup-records/${id}/mails`,
    method: 'get',
    params
  })
}

export const triggerBackup = (data) => {
  return request({
    url: '/backup/trigger',
    method: 'post',
    data: data ?? {}
  })
}

/** 当前配置的 IMAP 备份账号列表 */
export const getImapBackupUsers = () => {
  return request({
    url: '/backup/imap-users',
    method: 'get'
  })
}

// 恢复相关API
export const restoreMail = (data) => {
  return request({
    url: '/restore',
    method: 'post',
    data
  })
}

export const getRestoreRecords = (params) => {
  return request({
    url: '/restore-records',
    method: 'get',
    params
  })
}

// 认证相关API
export const login = (data) => {
  return request({
    url: '/auth/login',
    method: 'post',
    data
  })
}

export const logout = () => {
  return request({
    url: '/auth/logout',
    method: 'post'
  })
}

export const getCurrentUser = () => {
  return request({
    url: '/auth/me',
    method: 'get'
  })
}

/** 更新当前用户资料（用户名） */
export const updateProfile = (data) => {
  return request({
    url: '/auth/me',
    method: 'put',
    data
  })
}

/** 修改当前用户密码 */
export const changePassword = (data) => {
  return request({
    url: '/auth/password',
    method: 'put',
    data
  })
}

// 仪表盘统计（首页图表）
export const getDashboardStats = () => {
  return request({
    url: '/dashboard/stats',
    method: 'get'
  })
}
