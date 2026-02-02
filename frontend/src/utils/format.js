/**
 * 将 ISO 或常见日期字符串格式化为：YYYY-MM-DD HH:mm:ss
 * @param {string|Date|null|undefined} value - 原始时间值
 * @returns {string} 格式化后的时间，无效时返回 '-'
 */
export function formatDateTime(value) {
  if (value == null || value === '') return '-'
  const date = typeof value === 'string' ? new Date(value) : value
  if (Number.isNaN(date.getTime())) return '-'
  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  const h = String(date.getHours()).padStart(2, '0')
  const min = String(date.getMinutes()).padStart(2, '0')
  const s = String(date.getSeconds()).padStart(2, '0')
  return `${y}-${m}-${d} ${h}:${min}:${s}`
}

/**
 * 仅格式化为日期：YYYY-MM-DD
 */
export function formatDate(value) {
  if (value == null || value === '') return '-'
  const date = typeof value === 'string' ? new Date(value) : value
  if (Number.isNaN(date.getTime())) return '-'
  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}
