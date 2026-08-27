import { useAuthStore } from '@/stores/auth'

/**
 * 按钮级操作权限指令 v-permission="['system:user:add']"
 */
export const permissionDirective = {
  mounted(el, binding) {
    const { value } = binding
    const authStore = useAuthStore()

    if (value && value instanceof Array && value.length > 0) {
      const requiredPerms = value
      const user = authStore.user

      // 超级管理员拥有全权限
      if (user && (user.role === 'ADMIN' || (user.role_names && user.role_names.includes('ADMIN')))) {
        return
      }

      const userPerms = authStore.permissions || []
      const hasPerm = userPerms.some(perm => requiredPerms.includes(perm))

      if (!hasPerm) {
        el.parentNode && el.parentNode.removeChild(el)
      }
    }
  }
}

/**
 * 角色权限指令 v-role="['ADMIN', 'ENGINEER']"
 */
export const roleDirective = {
  mounted(el, binding) {
    const { value } = binding
    const authStore = useAuthStore()

    if (value && value instanceof Array && value.length > 0) {
      const requiredRoles = value
      const user = authStore.user

      const userRoles = [
        ...(user?.role ? [user.role] : []),
        ...(user?.role_names || [])
      ]

      const hasRole = userRoles.some(r => requiredRoles.includes(r))
      if (!hasRole) {
        el.parentNode && el.parentNode.removeChild(el)
      }
    }
  }
}
