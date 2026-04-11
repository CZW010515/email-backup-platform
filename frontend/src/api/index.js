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

// 垃圾邮件：违禁词 / 黑名单 / 拦截记录
export const getSpamKeywords = () =>
  request({ url: '/spam/keywords', method: 'get' })

export const postSpamKeyword = (data) =>
  request({ url: '/spam/keywords', method: 'post', data })

export const putSpamKeyword = (id, data) =>
  request({ url: `/spam/keywords/${id}`, method: 'put', data })

export const deleteSpamKeyword = (id) =>
  request({ url: `/spam/keywords/${id}`, method: 'delete' })

export const getSpamBlacklist = () =>
  request({ url: '/spam/blacklist', method: 'get' })

export const postSpamBlacklist = (data) =>
  request({ url: '/spam/blacklist', method: 'post', data })

export const deleteSpamBlacklist = (id) =>
  request({ url: `/spam/blacklist/${id}`, method: 'delete' })

export const getSpamInterceptions = (params) =>
  request({ url: '/spam/interceptions', method: 'get', params })

export const deleteSpamInterceptions = () =>
  request({ url: '/spam/interceptions', method: 'delete' })
