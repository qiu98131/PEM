import { defineStore } from 'pinia'
import api from '@/api'
import * as dd from 'dingtalk-jsapi'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: JSON.parse(localStorage.getItem('user') || 'null'),
    token: localStorage.getItem('token') || '',
    permissions: JSON.parse(localStorage.getItem('permissions') || '[]'),
    menus: JSON.parse(localStorage.getItem('menus') || '[]'),
    isDingTalk: false,
    mockUsers: [],
    authLoading: false,
    lastAuthError: null
  }),
  actions: {
    async initAuth() {
      // 1. 判断是否在钉钉客户端环境
      const ua = window.navigator.userAgent.toLowerCase()
      this.isDingTalk = ua.includes('dingtalk') || (typeof dd !== 'undefined' && dd.env && dd.env.platform !== 'notInDingTalk')
      
      // 加载测试模拟用户
      try {
        this.mockUsers = await api.get('/auth/mock-users')
      } catch (e) {
        console.warn('获取模拟用户失败:', e)
      }

      // 2. 如果在钉钉环境中，清除可能残留的本地 mock 缓存并进行真实免登
      if (this.isDingTalk) {
        if (this.user && (!this.user.dingtalk_userid || this.user.dingtalk_userid.startsWith('ding_00'))) {
          this.user = null
          this.token = ''
        }
        await this.loginWithDingTalk()
        return
      }

      // 3. 普通浏览器模式：如果本地已有合法登录信息，尝试刷新权限
      if (this.token && this.user) {
        this.fetchUserPermissions(this.user.id)
      }
    },

    async loginWithDingTalk() {
      this.authLoading = true
      this.lastAuthError = null
      try {
        const statusRes = await api.get('/dingtalk/status')
        let corpId = statusRes.corp_id

        if (!corpId || corpId === 'ding_corp_id_placeholder') {
          this.lastAuthError = '未配置企业 CorpId，请在设置中配置'
          return
        }

        const codeResult = await dd.runtime.permission.requestAuthCode({
          corpId: corpId
        })
        
        if (!codeResult || !codeResult.code) {
          throw new Error('钉钉未能返回授权 code')
        }

        const res = await api.post('/auth/dingtalk-login', { auth_code: codeResult.code })
        this.setAuth(res.user, res.access_token)
        this.lastAuthError = null
      } catch (err) {
        const msg = err.response?.data?.detail || err.message || (typeof err === 'string' ? err : JSON.stringify(err))
        this.lastAuthError = '钉钉免登异常: ' + msg
        console.error('钉钉免登失败:', err)
      } finally {
        this.authLoading = false
      }
    },

    async loginWithAuthCode(authCode) {
      this.authLoading = true
      try {
        const res = await api.post('/auth/dingtalk-login', { auth_code: authCode })
        this.setAuth(res.user, res.access_token)
        return res.user
      } finally {
        this.authLoading = false
      }
    },

    loginAsMock(userObjOrRole) {
      const target = typeof userObjOrRole === 'string' 
        ? this.mockUsers.find(u => u.username === userObjOrRole || u.role === userObjOrRole) || this.mockUsers[0]
        : userObjOrRole
      if (target) {
        this.setAuth(target, 'mock_token_' + target.id)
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