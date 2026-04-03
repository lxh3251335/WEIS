import request from './request'

// ---- 认证 ----
export const authApi = {
  register: (data) => request.post('/auth/register', data),
  login: (data) => request.post('/auth/login', data),
  getMe: () => request.get('/auth/me'),
  updateMe: (data) => request.put('/auth/me', data),
  changePassword: (data) => request.put('/auth/password', data),
}

// ---- 组织架构 ----
export const orgApi = {
  listUsers: () => request.get('/org/users'),
  listDepartments: () => request.get('/org/departments'),
  createDepartment: (data) => request.post('/org/departments', data),
  updateDepartment: (id, data) => request.put(`/org/departments/${id}`, data),
  deleteDepartment: (id) => request.delete(`/org/departments/${id}`),
  listTeams: (params) => request.get('/org/teams', { params }),
  createTeam: (data) => request.post('/org/teams', data),
  updateTeam: (id, data) => request.put(`/org/teams/${id}`, data),
  deleteTeam: (id) => request.delete(`/org/teams/${id}`),
}

// ---- 日报 ----
export const dailyApi = {
  create: (data) => request.post('/daily-reports', data),
  update: (id, data) => request.put(`/daily-reports/${id}`, data),
  list: (params) => request.get('/daily-reports', { params }),
  listMy: (params) => request.get('/daily-reports/my', { params }),
  get: (id) => request.get(`/daily-reports/${id}`),
  delete: (id) => request.delete(`/daily-reports/${id}`),
  addComment: (id, data) => request.post(`/daily-reports/${id}/comments`, data),
  toggleLike: (id) => request.post(`/daily-reports/${id}/like`),
  copyYesterday: () => request.get('/daily-reports/copy-yesterday'),
  getUserSummary: (userId, params) => request.get(`/daily-reports/summary/${userId}`, { params }),
  getVisibleUsers: () => request.get('/daily-reports/visible-users'),
  getSubmissionStatus: (params) => request.get('/daily-reports/submission-status', { params }),
}

// ---- 统计 ----
export const statsApi = {
  overview: () => request.get('/stats/overview'),
  ranking: (params) => request.get('/stats/ranking', { params }),
  unsubmitted: (params) => request.get('/stats/unsubmitted', { params }),
  teamStats: () => request.get('/stats/team-stats'),
}

// ---- 标签 ----
export const tagApi = {
  list: (params) => request.get('/tags', { params }),
  listGrouped: () => request.get('/tags/grouped'),
  listFrequent: () => request.get('/tags/frequent'),
  create: (data) => request.post('/tags', data),
  update: (id, data) => request.put(`/tags/${id}`, data),
  delete: (id) => request.delete(`/tags/${id}`),
  listCategories: () => request.get('/tags/categories'),
}

// ---- 文件上传 ----
export const uploadApi = {
  upload: (file, reportType = 'daily', reportId = 0) => {
    const formData = new FormData()
    formData.append('file', file)
    return request.post(`/upload?report_type=${reportType}&report_id=${reportId}`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  bindReport: (attachmentId, reportId) =>
    request.put(`/upload/${attachmentId}/bindreport?report_id=${reportId}`),
}

// ---- 通知 ----
export const notificationApi = {
  list: (params) => request.get('/notifications', { params }),
  unreadCount: () => request.get('/notifications/unread-count'),
  markRead: (id) => request.put(`/notifications/${id}/read`),
  markAllRead: () => request.put('/notifications/read-all'),
  sendReminder: (data) => request.post('/notifications/send-reminder', data),
  sendBatchReminder: (params) => request.post('/notifications/send-batch-reminder', null, { params }),
}

// ---- 周报 ----
export const weeklyApi = {
  create: (data) => request.post('/weekly-reports', data),
  update: (id, data) => request.put(`/weekly-reports/${id}`, data),
  list: (params) => request.get('/weekly-reports', { params }),
  listMy: (params) => request.get('/weekly-reports/my', { params }),
  get: (id) => request.get(`/weekly-reports/${id}`),
  delete: (id) => request.delete(`/weekly-reports/${id}`),
  importDaily: (params) => request.get('/weekly-reports/import-daily', { params }),
  smartGenerate: (params) => request.get('/weekly-reports/smart-generate', { params }),
}

// ---- 月报 ----
export const monthlyApi = {
  create: (data) => request.post('/monthly-reports', data),
  update: (id, data) => request.put(`/monthly-reports/${id}`, data),
  list: (params) => request.get('/monthly-reports', { params }),
  listMy: (params) => request.get('/monthly-reports/my', { params }),
  get: (id) => request.get(`/monthly-reports/${id}`),
  delete: (id) => request.delete(`/monthly-reports/${id}`),
  importWeekly: (params) => request.get('/monthly-reports/import-weekly', { params }),
}

// ---- 工作分析 ----
export const analysisApi = {
  tasks: (params) => request.get('/analysis/tasks', { params }),
  taskDetail: (tagId) => request.get(`/analysis/tasks/${tagId}`),
  personal: (params) => request.get('/analysis/personal', { params }),
  team: (params) => request.get('/analysis/team', { params }),
}

// ---- 管理 ----
export const adminApi = {
  listUsers: () => request.get('/admin/users'),
  createUser: (data) => request.post('/admin/users', data),
  updateUser: (id, data) => request.put(`/admin/users/${id}`, data),
}

// ---- 系统配置 ----
export const configApi = {
  getAll: () => request.get('/system-config'),
  update: (data) => request.put('/system-config', data),
}

// ---- 数据导出 ----
export const exportApi = {
  dailyReports: (params) => request.get('/export/daily-reports', { params, responseType: 'blob' }),
  stats: (params) => request.get('/export/stats', { params, responseType: 'blob' }),
}

// ---- 任务管理 ----
export const taskApi = {
  create: (data) => request.post('/tasks', data),
  update: (id, data) => request.put(`/tasks/${id}`, data),
  delete: (id) => request.delete(`/tasks/${id}`),
  list: (params) => request.get('/tasks', { params }),
  listMy: (params) => request.get('/tasks/my', { params }),
  get: (id) => request.get(`/tasks/${id}`),
  getKanban: (params) => request.get('/tasks/kanban', { params }),
  getByAssignee: (params) => request.get('/tasks/by-assignee', { params }),
  getStats: (params) => request.get('/tasks/stats', { params }),
  updateStatus: (id, status) => request.post(`/tasks/${id}/status`, null, { params: { status } }),
  assign: (id, assigneeId) => request.put(`/tasks/${id}/assign`, null, { params: { assignee_id: assigneeId } }),
  listComments: (id) => request.get(`/tasks/${id}/comments`),
  addComment: (id, data) => request.post(`/tasks/${id}/comments`, data),
  getDailyReports: (id) => request.get(`/tasks/${id}/daily-reports`),
  // 子任务管理
  createSubtask: (taskId, data) => request.post(`/tasks/${taskId}/subtasks`, data),
  createSubtasksBatch: (taskId, subtasks) => request.post(`/tasks/${taskId}/subtasks/batch`, subtasks),
  listSubtasks: (taskId) => request.get(`/tasks/${taskId}/subtasks`),
}
