import { computed, ref } from 'vue'

const TOKEN_KEY = 'evecert_auth_token'

export const currentUser = ref(null)
export const userRole = ref('')
export const userPermissions = ref([])
export const authReady = ref(false)
export const isAdmin = computed(() => userRole.value === 'admin')

function normalizeRole(role) {
  return role === 'admin' ? 'admin' : 'viewer'
}

export function getAuthToken() {
  if (typeof window === 'undefined') return ''
  return window.localStorage.getItem(TOKEN_KEY) || ''
}

export function hasAuthToken() {
  return Boolean(getAuthToken())
}

function setStoredToken(token) {
  if (typeof window === 'undefined') return
  if (token) {
    window.localStorage.setItem(TOKEN_KEY, token)
  } else {
    window.localStorage.removeItem(TOKEN_KEY)
  }
}

function applyAuthState(data = {}) {
  const role = normalizeRole(data.role)
  currentUser.value = {
    username: data.username || '',
    display_name: data.display_name || data.username || '',
    role,
  }
  userRole.value = role
  userPermissions.value = Array.isArray(data.permissions) ? data.permissions : []
}

export function clearAuthState() {
  setStoredToken('')
  currentUser.value = null
  userRole.value = ''
  userPermissions.value = []
  authReady.value = true
}

export async function login(username, password) {
  const response = await window.fetch('/api/auth/login', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ username, password }),
  })

  let payload = {}
  try {
    payload = await response.json()
  } catch (_error) {
    payload = {}
  }

  if (!response.ok) {
    throw new Error(payload.detail || '登录失败，请稍后重试')
  }

  setStoredToken(payload.token || '')
  applyAuthState({
    ...(payload.user || {}),
    permissions: payload.permissions || [],
  })
  authReady.value = true
  return payload
}

export async function logout() {
  const token = getAuthToken()

  try {
    if (token) {
      await window.fetch('/api/auth/logout', {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
        },
      })
    }
  } catch (_error) {
    // Best effort logout; local state is cleared regardless.
  }

  clearAuthState()
}

export function formatRoleLabel(role = userRole.value) {
  return normalizeRole(role) === 'admin' ? '管理员' : '普通用户'
}

export function formatPermissionLabel(permission) {
  switch (permission) {
    case 'read':
      return '查看'
    case 'edit':
      return '编辑'
    case 'delete':
      return '删除'
    case 'run':
      return '运行'
    default:
      return permission
  }
}

export async function syncAuthState() {
  if (typeof window === 'undefined') return

  const token = getAuthToken()
  if (!token) {
    clearAuthState()
    return
  }

  try {
    const response = await window.fetch('/api/auth/me', {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    })

    if (!response.ok) {
      throw new Error(`auth sync failed: ${response.status}`)
    }

    const data = await response.json()
    applyAuthState(data)
  } catch (error) {
    console.warn('同步登录状态失败，已清除本地登录信息。', error)
    clearAuthState()
    return
  }

  authReady.value = true
}
