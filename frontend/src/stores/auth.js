import { defineStore } from 'pinia'
import api from '@/api'
import * as dd from 'dingtalk-jsapi'

let dingtalkLoginPromise = null

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: JSON.parse(localStorage.getItem('user') || 'null'),
    token: localStorage.getItem('token') || '',
    permissions: JSON.parse(localStorage.getItem('permissions') || '[]'),
    menus: (() => {
      try {
        const list = JSON.parse(localStorage.getItem('menus') || '[]')
        const isLegacy = list.some(m => m.code === 'erp:dir' && m.children?.some(c => c.type === 'MENU'))
        if (isLegacy) {
          localStorage.removeItem('menus')
          return []
        }
        return list
      } catch (e) {
        return []
      }
    })(),
    isDingTalk: typeof window !== 'undefined' && window.navigator.userAgent.toLowerCase().includes('dingtalk'),
    authLoading: false,
    lastAuthError: null
  }),
  actions: {
    async initAuth() {
      // 1. 判断是否在钉钉客户端环境 (严格匹配 UserAgent 中的 dingtalk 标识)
      const ua = window.navigator.userAgent.toLowerCase()
      this.isDingTalk = ua.includes('dingtalk')

      // 2. 如果在钉钉客户端环境中，优先校验已有实名会话，未登录时执行本人静默免登
      if (this.isDingTalk) {
        if (this.token && this.user && this.user.id) {
          await this.fetchUserPermissions(this.user.id)
          return
        }
        await this.loginWithDingTalk()
        return
      }

      // 3. 普通浏览器模式：如果本地已有合法登录信息，强制刷新最新分级权限树
      if (this.token && this.user) {
        await this.fetchUserPermissions(this.user.id)
      }
    },

    async loginWithPassword(username, password) {
      this.authLoading = true
      this.lastAuthError = null
      try {
        const res = await api.post('/auth/login', {
          username: username.trim(),
          password: password.trim()
        })
        this.setAuth(res.user, res.access_token)
        return res.user
      } catch (err) {
        const msg = err.response?.data?.detail || err.message || '登录失败'
        this.lastAuthError = msg
        throw err
      } finally {
        this.authLoading = false
      }
    },

    async loginWithDingTalk() {
      if (dingtalkLoginPromise) {
        return dingtalkLoginPromise
      }
      this.authLoading = true
      this.lastAuthError = null
      dingtalkLoginPromise = (async () => {
        try {
          const statusRes = await api.get('/dingtalk/status')
          const corpId = statusRes.corp_id

          if (!corpId || corpId === 'ding_corp_id_placeholder') {
            this.lastAuthError = '未配置企业 CorpId，请联系管理员配置'
            return
          }

          // 兼容 Promise 与回调获取钉钉端内免登 code
          const authCode = await new Promise((resolve, reject) => {
            if (typeof dd !== 'undefined' && dd.runtime && dd.runtime.permission && dd.runtime.permission.requestAuthCode) {
              dd.runtime.permission.requestAuthCode({
                corpId: corpId,
                onSuccess: (info) => {
                  if (info && info.code) resolve(info.code)
                  else reject(new Error('未能获取有效的授权码'))
                },
                onFail: (err) => {
                  reject(err)
                }
              })
            } else {
              // 尝试直接 promise
              dd.runtime.permission.requestAuthCode({ corpId: corpId })
                .then((res) => resolve(res.code))
                .catch((err) => reject(err))
            }
          })

          if (!authCode) {
            throw new Error('钉钉端内授权码为空')
          }

          // 调用专用 jsapi 免登接口
          const res = await api.post('/auth/dingtalk-login', {
            auth_code: authCode,
            auth_type: 'jsapi'
          })
          this.setAuth(res.user, res.access_token)
          this.lastAuthError = null
          return res.user
        } catch (err) {
          const msg = err.response?.data?.detail || err.message || (typeof err === 'string' ? err : JSON.stringify(err))
          this.lastAuthError = '钉钉免登异常: ' + msg
          console.error('钉钉端内免登失败:', err)
          throw err
        } finally {
          this.authLoading = false
          dingtalkLoginPromise = null
        }
      })()
      return dingtalkLoginPromise
    },

    async loginWithAuthCode(authCode) {
      this.authLoading = true
      try {
        const res = await api.post('/auth/dingtalk-login', {
          auth_code: authCode,
          auth_type: 'oauth'
        })
        this.setAuth(res.user, res.access_token)
        return res.user
      } finally {
        this.authLoading = false
      }
    },

    async fetchUserPermissions(userId) {
      if (!userId) return
      try {
        const res = await api.get(`/auth/user-permissions/${userId}`)
        if (res) {
          this.permissions = res.permissions || []
          this.menus = res.menus || []
          localStorage.setItem('permissions', JSON.stringify(this.permissions))
          localStorage.setItem('menus', JSON.stringify(this.menus))
        }
      } catch (e) {
        console.warn('获取用户权限集合异常:', e)
      }
    },

    setAuth(user, token) {
      this.user = user
      this.token = token
      localStorage.setItem('user', JSON.stringify(user))
      localStorage.setItem('token', token)
      if (user && user.id) {
        this.fetchUserPermissions(user.id)
      }
    },

    logout() {
      this.user = null
      this.token = ''
      this.permissions = []
      this.menus = []
      localStorage.removeItem('user')
      localStorage.removeItem('token')
      localStorage.removeItem('permissions')
      localStorage.removeItem('menus')
    }
  }
})