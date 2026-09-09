import axios, { type AxiosInstance, type AxiosRequestConfig } from 'axios'

function clearAuthAndRedirectToLogin() {
  localStorage.removeItem('token')
  localStorage.removeItem('user')
  localStorage.removeItem('permissions')
  localStorage.removeItem('menus')
  if (window.location.pathname !== '/login') {
    window.location.href = '/login?expired=1'
  }
}

function attachRequestAuth(instance: AxiosInstance) {
  instance.interceptors.request.use((config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = 'Bearer ' + token
    }
    return config
  })
}

function attachUnauthorizedHandler(instance: AxiosInstance) {
  instance.interceptors.response.use(
    (res) => res,
    (err) => {
      console.error('API Request Error:', err.response?.data || err.message)
      if (err.response && (err.response.status === 401 || err.response.data?.code === 401)) {
        clearAuthAndRedirectToLogin()
      }
      return Promise.reject(err)
    }
  )
}

/** 遗留页面客户端：拦截器已解包 { code, msg, data }，调用方拿到的是 data */
export interface UnwrappedApiClient {
  get<T = any>(url: string, config?: AxiosRequestConfig): Promise<T>
  delete<T = any>(url: string, config?: AxiosRequestConfig): Promise<T>
  head<T = any>(url: string, config?: AxiosRequestConfig): Promise<T>
  options<T = any>(url: string, config?: AxiosRequestConfig): Promise<T>
  post<T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T>
  put<T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T>
  patch<T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T>
  interceptors: AxiosInstance['interceptors']
  defaults: AxiosInstance['defaults']
}

/**
 * 遗留页面客户端：baseURL=/api/v1，成功时解包 { code, msg, data } 的 data。
 * 新代码请优先使用 `@/api/generated` 中的 SDK。
 */
export function createLegacyApiClient(): UnwrappedApiClient {
  const instance = axios.create({
    baseURL: '/api/v1',
    timeout: 15000
  })
  attachRequestAuth(instance)
  instance.interceptors.response.use(
    (res) => {
      const payload = res.data
      if (payload && typeof payload === 'object' && 'code' in payload) {
        if (payload.code === 0) {
          return payload.data !== undefined ? payload.data : payload
        }
        const err = new Error(payload.msg || '业务请求异常') as Error & {
          response: { data: { detail: string; code: number } }
        }
        err.response = { data: { detail: payload.msg, code: payload.code } }
        return Promise.reject(err)
      }
      return payload
    },
    (err) => {
      console.error('API Request Error:', err.response?.data || err.message)
      if (err.response && (err.response.status === 401 || err.response.data?.code === 401)) {
        clearAuthAndRedirectToLogin()
      }
      return Promise.reject(err)
    }
  )
  return instance as unknown as UnwrappedApiClient
}

/** 供 OpenAPI 生成客户端使用：保留完整 AxiosResponse，不做业务解包 */
export function createOpenApiAxios(): AxiosInstance {
  const instance = axios.create({
    timeout: 15000
  })
  attachRequestAuth(instance)
  attachUnauthorizedHandler(instance)
  instance.interceptors.response.use((res) => {
    const payload = res.data
    if (payload && typeof payload === 'object' && 'code' in payload && payload.code !== 0) {
      const err = new Error(payload.msg || '业务请求异常') as Error & {
        response: { data: { detail: string; code: number } }
      }
      err.response = { data: { detail: payload.msg, code: payload.code } }
      return Promise.reject(err)
    }
    return res
  })
  return instance
}

const api = createLegacyApiClient()
export default api
