import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 15000
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = 'Bearer ' + token
  }
  return config
})

api.interceptors.response.use(
  (res) => {
    const payload = res.data
    // 统一响应体解包与业务拦截 (code === 0 成功)
    if (payload && typeof payload === 'object' && 'code' in payload) {
      if (payload.code === 0) {
        return payload.data !== undefined ? payload.data : payload
      } else {
        const err = new Error(payload.msg || '业务请求异常')
        err.response = { data: { detail: payload.msg, code: payload.code } }
        return Promise.reject(err)
      }
    }
    return payload
  },
  (err) => {
    console.error('API Request Error:', err.response?.data || err.message)
    if (err.response && (err.response.status === 401 || err.response.data?.code === 401)) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      localStorage.removeItem('permissions')
      localStorage.removeItem('menus')
      if (window.location.pathname !== '/login') {
        window.location.href = '/login?expired=1'
      }
    }
    return Promise.reject(err)
  }
)

export default api