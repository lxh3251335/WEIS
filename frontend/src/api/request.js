import axios from 'axios'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import router from '@/router'

const request = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

request.interceptors.request.use((config) => {
  const userStore = useUserStore()
  if (userStore.token) {
    config.headers.Authorization = `Bearer ${userStore.token}`
  }
  return config
})

request.interceptors.response.use(
  (response) => {
    if (response.config.responseType === 'blob') {
      return response.data
    }
    return response.data
  },
  async (error) => {
    if (!error.response) {
      const code = error.code
      if (code === 'ECONNABORTED' || code === 'ETIMEDOUT') {
        ElMessage.error('请求超时，请检查网络后重试')
      } else if (code === 'ERR_NETWORK') {
        ElMessage.error('无法连接到服务器，请确认服务是否启动')
      } else {
        ElMessage.error('网络异常，请稍后重试')
      }
      return Promise.reject(error)
    }

    let msg = '请求失败'

    if (error.response.data instanceof Blob) {
      try {
        const text = await error.response.data.text()
        const json = JSON.parse(text)
        msg = json.detail || msg
      } catch {
        msg = '文件下载失败'
      }
    } else {
      msg = error.response.data?.detail || msg
      if (Array.isArray(msg)) {
        msg = msg.map(m => m.msg).join(', ')
      }
    }

    const status = error.response.status

    if (status === 401) {
      const userStore = useUserStore()
      userStore.logout()
      router.push('/login')
      ElMessage.error('登录已过期，请重新登录')
    } else if (status === 403) {
      ElMessage.error('没有权限执行此操作')
    } else {
      ElMessage.error(msg)
    }

    return Promise.reject(error)
  }
)

export default request
