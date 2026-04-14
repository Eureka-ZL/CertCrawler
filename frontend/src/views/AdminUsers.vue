<template>
  <div class="w-full mx-auto font-sans text-slate-800">
    <div class="mb-8 flex flex-col gap-4 xl:flex-row xl:items-end xl:justify-between">
      <div>
        <p class="text-xs font-black uppercase tracking-[0.28em] text-indigo-500">管理员中心</p>
        <h1 class="mt-3 text-4xl font-black tracking-tight text-slate-900">用户管理</h1>
        <p class="mt-3 max-w-2xl text-sm leading-7 text-slate-500">
          统一管理系统登录账号、角色和状态。管理员可以创建用户、重置密码、启停账号和调整权限范围。
        </p>
      </div>
      <div class="flex flex-wrap gap-3">
        <button
          @click="fetchUsers"
          class="inline-flex items-center gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-bold text-slate-600 shadow-sm transition hover:border-indigo-200 hover:text-indigo-600"
        >
          <RefreshCwIcon class="h-4 w-4" :class="{ 'animate-spin': loading }" />
          刷新列表
        </button>
        <button
          @click="openCreateModal"
          class="inline-flex items-center gap-2 rounded-2xl bg-[linear-gradient(135deg,#4f46e5_0%,#7c3aed_100%)] px-5 py-3 text-sm font-black text-white shadow-[0_18px_40px_rgba(99,102,241,0.25)] transition hover:translate-y-[-1px]"
        >
          <PlusIcon class="h-4 w-4" />
          新建用户
        </button>
      </div>
    </div>

    <div class="mb-8 grid gap-6 md:grid-cols-3">
      <div class="rounded-[2rem] border border-white/70 bg-white/90 p-6 shadow-xl shadow-slate-200/50">
        <p class="text-sm font-bold text-slate-500">账号总数</p>
        <p class="mt-4 text-4xl font-black tracking-tight text-slate-900">{{ users.length }}</p>
      </div>
      <div class="rounded-[2rem] border border-white/70 bg-white/90 p-6 shadow-xl shadow-slate-200/50">
        <p class="text-sm font-bold text-slate-500">管理员</p>
        <p class="mt-4 text-4xl font-black tracking-tight text-indigo-600">{{ adminCount }}</p>
      </div>
      <div class="rounded-[2rem] border border-white/70 bg-white/90 p-6 shadow-xl shadow-slate-200/50">
        <p class="text-sm font-bold text-slate-500">启用账号</p>
        <p class="mt-4 text-4xl font-black tracking-tight text-emerald-600">{{ enabledCount }}</p>
      </div>
    </div>

    <div class="rounded-[2.5rem] border border-white/70 bg-white/90 shadow-[0_25px_70px_rgba(15,23,42,0.08)] backdrop-blur-xl overflow-hidden">
      <div class="border-b border-slate-100 px-6 py-5">
        <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <h2 class="text-xl font-black text-slate-900">系统账号列表</h2>
            <p class="mt-1 text-sm text-slate-500">用户名唯一，删除和降级管理员时会做最小安全保护。</p>
          </div>
          <div class="relative w-full lg:w-72">
            <SearchIcon class="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              v-model.trim="keyword"
              type="text"
              placeholder="搜索用户名或显示名称"
              class="h-12 w-full rounded-2xl border border-slate-200 bg-slate-50 pl-11 pr-4 text-sm font-semibold text-slate-700 outline-none transition focus:border-indigo-300 focus:bg-white focus:ring-4 focus:ring-indigo-50"
            />
          </div>
        </div>
      </div>

      <div class="overflow-x-auto">
        <table class="min-w-full">
          <thead class="bg-slate-50/90">
            <tr class="text-left">
              <th class="px-6 py-4 text-xs font-black uppercase tracking-[0.22em] text-slate-400">用户</th>
              <th class="px-6 py-4 text-xs font-black uppercase tracking-[0.22em] text-slate-400">角色</th>
              <th class="px-6 py-4 text-xs font-black uppercase tracking-[0.22em] text-slate-400">状态</th>
              <th class="px-6 py-4 text-xs font-black uppercase tracking-[0.22em] text-slate-400">创建时间</th>
              <th class="px-6 py-4 text-right text-xs font-black uppercase tracking-[0.22em] text-slate-400">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="loading">
              <td colspan="5" class="px-6 py-12 text-center text-sm font-semibold text-slate-400">正在加载账号列表...</td>
            </tr>
            <tr v-else-if="filteredUsers.length === 0">
              <td colspan="5" class="px-6 py-12 text-center text-sm font-semibold text-slate-400">当前没有匹配的账号。</td>
            </tr>
            <tr
              v-for="user in filteredUsers"
              :key="user.id"
              class="border-t border-slate-100 transition hover:bg-slate-50/80"
            >
              <td class="px-6 py-5 align-top">
                <div class="flex items-center gap-3">
                  <div class="flex h-12 w-12 items-center justify-center rounded-2xl bg-slate-100 text-sm font-black text-slate-600">
                    {{ user.display_name?.charAt(0)?.toUpperCase() || user.username.charAt(0).toUpperCase() }}
                  </div>
                  <div class="min-w-0">
                    <p class="truncate text-sm font-black text-slate-900">{{ user.display_name || user.username }}</p>
                    <p class="mt-1 text-xs font-semibold text-slate-500">{{ user.username }}</p>
                  </div>
                </div>
              </td>
              <td class="px-6 py-5 align-top">
                <span
                  class="inline-flex rounded-full px-3 py-1 text-xs font-black"
                  :class="user.role === 'admin' ? 'bg-indigo-50 text-indigo-600' : 'bg-slate-100 text-slate-600'"
                >
                  {{ user.role === 'admin' ? '管理员' : '普通用户' }}
                </span>
              </td>
              <td class="px-6 py-5 align-top">
                <span
                  class="inline-flex rounded-full px-3 py-1 text-xs font-black"
                  :class="user.enabled ? 'bg-emerald-50 text-emerald-600' : 'bg-rose-50 text-rose-600'"
                >
                  {{ user.enabled ? '启用中' : '已停用' }}
                </span>
              </td>
              <td class="px-6 py-5 align-top text-sm font-semibold text-slate-500">
                {{ formatDate(user.created_at) }}
              </td>
              <td class="px-6 py-5 align-top">
                <div class="flex flex-wrap justify-end gap-2">
                  <button
                    @click="openEditModal(user)"
                    class="rounded-2xl border border-slate-200 bg-white px-4 py-2 text-xs font-black text-slate-600 shadow-sm transition hover:border-indigo-200 hover:text-indigo-600"
                  >
                    编辑
                  </button>
                  <button
                    @click="openPasswordModal(user)"
                    class="rounded-2xl border border-slate-200 bg-white px-4 py-2 text-xs font-black text-slate-600 shadow-sm transition hover:border-amber-200 hover:text-amber-600"
                  >
                    重置密码
                  </button>
                  <button
                    @click="deleteUser(user)"
                    class="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-2 text-xs font-black text-rose-600 shadow-sm transition hover:bg-rose-100"
                  >
                    删除
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <Teleport to="body">
      <div
        v-if="showEditor"
        class="fixed inset-0 z-[90] flex items-center justify-center bg-slate-900/45 p-4 backdrop-blur-sm"
        @click.self="closeEditor"
      >
        <div class="w-full max-w-xl rounded-[2rem] bg-white p-7 shadow-[0_30px_80px_rgba(15,23,42,0.2)]">
          <div class="flex items-start justify-between gap-4">
            <div>
              <p class="text-xs font-black uppercase tracking-[0.24em] text-indigo-500">
                {{ editorMode === 'create' ? '创建账号' : '编辑账号' }}
              </p>
              <h3 class="mt-2 text-2xl font-black text-slate-900">
                {{ editorMode === 'create' ? '新建系统用户' : `编辑 ${editorForm.username}` }}
              </h3>
            </div>
            <button @click="closeEditor" class="rounded-full p-2 text-slate-400 transition hover:bg-slate-100 hover:text-slate-600">
              <XIcon class="h-5 w-5" />
            </button>
          </div>

          <div class="mt-6 space-y-5">
            <label class="block">
              <span class="mb-2 block text-sm font-bold text-slate-600">用户名</span>
              <input
                v-model.trim="editorForm.username"
                :disabled="editorMode === 'edit'"
                type="text"
                class="h-12 w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 text-sm font-semibold text-slate-800 outline-none transition focus:border-indigo-300 focus:bg-white focus:ring-4 focus:ring-indigo-50 disabled:cursor-not-allowed disabled:bg-slate-100"
              />
            </label>
            <label class="block">
              <span class="mb-2 block text-sm font-bold text-slate-600">显示名称</span>
              <input
                v-model.trim="editorForm.display_name"
                type="text"
                class="h-12 w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 text-sm font-semibold text-slate-800 outline-none transition focus:border-indigo-300 focus:bg-white focus:ring-4 focus:ring-indigo-50"
              />
            </label>
            <div class="grid gap-5 md:grid-cols-2">
              <label class="block">
                <span class="mb-2 block text-sm font-bold text-slate-600">角色</span>
                <select
                  v-model="editorForm.role"
                  class="h-12 w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 text-sm font-semibold text-slate-800 outline-none transition focus:border-indigo-300 focus:bg-white focus:ring-4 focus:ring-indigo-50"
                >
                  <option value="admin">管理员</option>
                  <option value="viewer">普通用户</option>
                </select>
              </label>
              <label class="block">
                <span class="mb-2 block text-sm font-bold text-slate-600">状态</span>
                <select
                  v-model="editorForm.enabled"
                  class="h-12 w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 text-sm font-semibold text-slate-800 outline-none transition focus:border-indigo-300 focus:bg-white focus:ring-4 focus:ring-indigo-50"
                >
                  <option :value="true">启用</option>
                  <option :value="false">停用</option>
                </select>
              </label>
            </div>
            <label v-if="editorMode === 'create'" class="block">
              <span class="mb-2 block text-sm font-bold text-slate-600">初始密码</span>
              <input
                v-model="editorForm.password"
                type="password"
                class="h-12 w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 text-sm font-semibold text-slate-800 outline-none transition focus:border-indigo-300 focus:bg-white focus:ring-4 focus:ring-indigo-50"
              />
            </label>
          </div>

          <div class="mt-7 flex justify-end gap-3">
            <button @click="closeEditor" class="rounded-2xl border border-slate-200 bg-white px-5 py-3 text-sm font-black text-slate-500 shadow-sm transition hover:border-slate-300 hover:text-slate-700">
              取消
            </button>
            <button @click="submitEditor" class="rounded-2xl bg-[linear-gradient(135deg,#4f46e5_0%,#7c3aed_100%)] px-6 py-3 text-sm font-black text-white shadow-[0_16px_34px_rgba(99,102,241,0.25)] transition hover:translate-y-[-1px]">
              {{ editorMode === 'create' ? '创建用户' : '保存修改' }}
            </button>
          </div>
        </div>
      </div>
    </Teleport>

    <Teleport to="body">
      <div
        v-if="showPasswordEditor"
        class="fixed inset-0 z-[90] flex items-center justify-center bg-slate-900/45 p-4 backdrop-blur-sm"
        @click.self="closePasswordEditor"
      >
        <div class="w-full max-w-lg rounded-[2rem] bg-white p-7 shadow-[0_30px_80px_rgba(15,23,42,0.2)]">
          <div class="flex items-start justify-between gap-4">
            <div>
              <p class="text-xs font-black uppercase tracking-[0.24em] text-amber-500">密码管理</p>
              <h3 class="mt-2 text-2xl font-black text-slate-900">重置 {{ passwordTarget?.username }} 的密码</h3>
            </div>
            <button @click="closePasswordEditor" class="rounded-full p-2 text-slate-400 transition hover:bg-slate-100 hover:text-slate-600">
              <XIcon class="h-5 w-5" />
            </button>
          </div>

          <label class="mt-6 block">
            <span class="mb-2 block text-sm font-bold text-slate-600">新密码</span>
            <input
              v-model="passwordForm.password"
              type="password"
              class="h-12 w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 text-sm font-semibold text-slate-800 outline-none transition focus:border-indigo-300 focus:bg-white focus:ring-4 focus:ring-indigo-50"
            />
          </label>

          <div class="mt-7 flex justify-end gap-3">
            <button @click="closePasswordEditor" class="rounded-2xl border border-slate-200 bg-white px-5 py-3 text-sm font-black text-slate-500 shadow-sm transition hover:border-slate-300 hover:text-slate-700">
              取消
            </button>
            <button @click="submitPasswordReset" class="rounded-2xl bg-amber-500 px-6 py-3 text-sm font-black text-white shadow-[0_16px_34px_rgba(245,158,11,0.25)] transition hover:translate-y-[-1px]">
              重置密码
            </button>
          </div>
        </div>
      </div>
    </Teleport>

    <Teleport to="body">
      <div v-if="toast.show" class="fixed right-6 top-6 z-[100]">
        <div
          class="min-w-[280px] rounded-2xl border bg-white px-4 py-3 shadow-[0_18px_50px_rgba(15,23,42,0.16)]"
          :class="toast.type === 'error' ? 'border-rose-200 text-rose-600' : 'border-emerald-200 text-emerald-600'"
        >
          <p class="text-sm font-black">{{ toast.title }}</p>
          <p class="mt-1 text-xs font-semibold text-slate-500">{{ toast.message }}</p>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import axios from 'axios'
import { PlusIcon, RefreshCwIcon, SearchIcon, XIcon } from 'lucide-vue-next'

const users = ref([])
const loading = ref(false)
const keyword = ref('')

const showEditor = ref(false)
const editorMode = ref('create')
const editorTarget = ref(null)
const showPasswordEditor = ref(false)
const passwordTarget = ref(null)

const editorForm = reactive({
  username: '',
  display_name: '',
  role: 'viewer',
  enabled: true,
  password: '',
})

const passwordForm = reactive({
  password: '',
})

const toast = reactive({
  show: false,
  title: '',
  message: '',
  type: 'success',
})

let toastTimer = null

const filteredUsers = computed(() => {
  const q = keyword.value.trim().toLowerCase()
  if (!q) return users.value
  return users.value.filter((user) => {
    return [user.username, user.display_name, user.role]
      .filter(Boolean)
      .some((value) => String(value).toLowerCase().includes(q))
  })
})

const adminCount = computed(() => users.value.filter((user) => user.role === 'admin').length)
const enabledCount = computed(() => users.value.filter((user) => user.enabled).length)

function showToast(title, message, type = 'success') {
  toast.show = true
  toast.title = title
  toast.message = message
  toast.type = type
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => {
    toast.show = false
  }, 2600)
}

function formatDate(value) {
  if (!value) return '--'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
}

async function fetchUsers() {
  loading.value = true
  try {
    const response = await axios.get('/api/admin/users')
    users.value = response.data
  } catch (error) {
    showToast('加载失败', error?.response?.data?.detail || '无法获取用户列表', 'error')
  } finally {
    loading.value = false
  }
}

function resetEditorForm() {
  editorForm.username = ''
  editorForm.display_name = ''
  editorForm.role = 'viewer'
  editorForm.enabled = true
  editorForm.password = ''
}

function openCreateModal() {
  editorMode.value = 'create'
  editorTarget.value = null
  resetEditorForm()
  showEditor.value = true
}

function openEditModal(user) {
  editorMode.value = 'edit'
  editorTarget.value = user
  editorForm.username = user.username
  editorForm.display_name = user.display_name || ''
  editorForm.role = user.role
  editorForm.enabled = user.enabled
  editorForm.password = ''
  showEditor.value = true
}

function closeEditor() {
  showEditor.value = false
}

async function submitEditor() {
  try {
    if (editorMode.value === 'create') {
      await axios.post('/api/admin/users', { ...editorForm })
      showToast('创建成功', '新账号已经加入系统')
    } else if (editorTarget.value) {
      await axios.put(`/api/admin/users/${editorTarget.value.id}`, {
        display_name: editorForm.display_name,
        role: editorForm.role,
        enabled: editorForm.enabled,
      })
      showToast('保存成功', '账号信息已更新')
    }

    closeEditor()
    await fetchUsers()
  } catch (error) {
    showToast('操作失败', error?.response?.data?.detail || '请稍后重试', 'error')
  }
}

function openPasswordModal(user) {
  passwordTarget.value = user
  passwordForm.password = ''
  showPasswordEditor.value = true
}

function closePasswordEditor() {
  showPasswordEditor.value = false
  passwordTarget.value = null
}

async function submitPasswordReset() {
  if (!passwordTarget.value) return
  try {
    await axios.put(`/api/admin/users/${passwordTarget.value.id}/password`, { ...passwordForm })
    showToast('重置成功', `已更新 ${passwordTarget.value.username} 的密码`)
    closePasswordEditor()
    await fetchUsers()
  } catch (error) {
    showToast('重置失败', error?.response?.data?.detail || '请稍后重试', 'error')
  }
}

async function deleteUser(user) {
  const confirmed = window.confirm(`确认删除账号“${user.username}”吗？此操作不可撤回。`)
  if (!confirmed) return

  try {
    await axios.delete(`/api/admin/users/${user.id}`)
    showToast('删除成功', `账号 ${user.username} 已删除`)
    await fetchUsers()
  } catch (error) {
    showToast('删除失败', error?.response?.data?.detail || '请稍后重试', 'error')
  }
}

onMounted(() => {
  fetchUsers()
})
</script>
