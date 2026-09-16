import { useAuthStore } from '@/stores/auth'
import type { Directive, DirectiveBinding } from 'vue'

/**
 * 校验当前登录用户是否拥有指定权限点
 * @param requiredPerms 单个权限编码字符串或权限编码数组，如 'plm:item:create' 或 ['plm:item:create']
 */
export function hasPermission(requiredPerms: string | string[]): boolean {
  if (!requiredPerms || (Array.isArray(requiredPerms) && requiredPerms.length === 0)) {
    return true
  }

  // 0. 开发阶段所有人权限全部开通
  if (import.meta.env.DEV) {
    return true
  }

  const authStore = useAuthStore()
  const user = authStore.user

  // 1. 超级管理员拥有全站所有权限点
  if (user && (user.role === 'ADMIN' || user.role === 'SUPERADMIN' || user.role_names?.includes('ADMIN'))) {
    return true
  }

  const userPerms: string[] = authStore.permissions || []
  if (userPerms.includes('*:*:*')) {
    return true
  }

  const targets = Array.isArray(requiredPerms) ? requiredPerms : [requiredPerms]
  return targets.some(p => userPerms.includes(p))
}

/**
 * 校验当前登录用户是否拥有指定角色
 */
export function hasRole(requiredRoles: string | string[]): boolean {
  if (!requiredRoles || (Array.isArray(requiredRoles) && requiredRoles.length === 0)) {
    return true
  }

  // 0. 开发阶段所有人角色全部开通
  if (import.meta.env.DEV) {
    return true
  }

  const authStore = useAuthStore()
  const user = authStore.user

  const userRoles: string[] = [
    ...(user?.role ? [user.role] : []),
    ...(user?.role_names || [])
  ]

  if (userRoles.includes('ADMIN') || userRoles.includes('SUPERADMIN')) {
    return true
  }

  const targets = Array.isArray(requiredRoles) ? requiredRoles : [requiredRoles]
  return targets.some(r => userRoles.includes(r))
}

function checkPermission(el: HTMLElement, binding: DirectiveBinding) {
  const { value } = binding
  if (!hasPermission(value)) {
    if (el.parentNode) {
      el.parentNode.removeChild(el)
    } else {
      el.style.display = 'none'
    }
  }
}

function checkRole(el: HTMLElement, binding: DirectiveBinding) {
  const { value } = binding
  if (!hasRole(value)) {
    if (el.parentNode) {
      el.parentNode.removeChild(el)
    } else {
      el.style.display = 'none'
    }
  }
}

/**
 * 按钮级操作权限指令 v-permission=\"['system:user:add']\" 或 v-permission=\"'plm:item:create'\"
 */
export const permissionDirective: Directive = {
  mounted(el: HTMLElement, binding: DirectiveBinding) {
    checkPermission(el, binding)
  },
  updated(el: HTMLElement, binding: DirectiveBinding) {
    checkPermission(el, binding)
  }
}

/**
 * 角色权限指令 v-role=\"['ADMIN', 'ENGINEER']\"
 */
export const roleDirective: Directive = {
  mounted(el: HTMLElement, binding: DirectiveBinding) {
    checkRole(el, binding)
  },
  updated(el: HTMLElement, binding: DirectiveBinding) {
    checkRole(el, binding)
  }
}
