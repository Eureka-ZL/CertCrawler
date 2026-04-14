<template>
  <div>
    <!-- Header -->
    <div class="sm:flex sm:justify-between sm:items-center mb-8">
        <div class="mb-4 sm:mb-0">
            <h1 class="text-2xl md:text-3xl text-slate-800 font-bold">新闻爬虫管理</h1>
        </div>
        <div class="grid grid-flow-col sm:auto-cols-max justify-start sm:justify-end gap-2">
            <button @click="refresh" class="btn-mosaic-secondary">
                <RefreshCwIcon class="w-4 h-4 text-slate-500" :class="{'animate-spin': loading}"/>
                <span class="hidden xs:block ml-2">刷新</span>
            </button>
            <button v-if="isAdmin" class="btn-mosaic-primary">
                <PlusIcon class="w-4 h-4 text-indigo-100" />
                <span class="hidden xs:block ml-2">添加爬虫</span>
            </button>
        </div>
    </div>

    <!-- Cards Grid -->
    <div class="grid grid-cols-12 gap-6">
        <div v-for="task in tasks" :key="task.id" class="col-span-full sm:col-span-6 xl:col-span-4 bg-white shadow-sm rounded-xl border border-slate-200">
            <div class="flex flex-col h-full p-5">
                <div class="flex justify-between items-start">
                    <!-- Icon -->
                    <header>
                        <div class="flex items-center mb-2">
                            <div class="w-10 h-10 rounded-full flex items-center justify-center shrink-0 mr-3" :class="[isSGS(task.spider_id) ? 'bg-blue-100 text-blue-600' : isUL(task.spider_id) ? 'bg-emerald-100 text-emerald-600' : 'bg-orange-100 text-orange-600']">
                                <GlobeIcon class="w-5 h-5"/>
                            </div>
                            <h2 class="text-lg font-semibold text-slate-800 truncate">{{ task.name }}</h2>
                        </div>
                    </header>
                    <!-- Menu Button (Placeholder) -->
                    <button class="text-slate-400 hover:text-slate-500 rounded-full">
                        <span class="sr-only">菜单</span>
                        <MoreHorizontalIcon class="w-5 h-5"/>
                    </button>
                </div>
                
                <div class="grow mt-2 mb-4">
                    <div class="text-sm text-slate-500 mb-2 font-mono bg-slate-50 px-2 py-1 rounded-lg inline-block">{{ task.spider_id }}</div>
                    <div class="text-sm">
                        调度周期: <span class="font-medium text-slate-800">{{ task.cron_expression }}</span>
                    </div>
                </div>

                <div class="border-t border-slate-100 pt-5 flex justify-between items-center">
                    <!-- Status -->
                    <div class="flex items-center">
                        <!-- Running State -->
                        <template v-if="task.is_running">
                            <span class="relative flex h-2.5 w-2.5 mr-2">
                              <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                              <span class="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500"></span>
                            </span>
                            <div class="text-sm font-bold text-emerald-600">正在运行...</div>
                        </template>
                        <!-- Idle State -->
                        <template v-else>
                             <div class="w-2 h-2 rounded-full mr-2" :class="task.enabled ? 'bg-blue-400' : 'bg-slate-300'"></div>
                             <div class="text-sm font-medium text-slate-500">{{ task.enabled ? '就绪' : '已禁用' }}</div>
                        </template>
                    </div>
                    <!-- Actions -->
                    <div class="flex items-center gap-3">
                        <button v-if="isAdmin" @click="editTask(task)" class="text-slate-400 hover:text-slate-500"><SettingsIcon class="w-4 h-4"/></button>
                        
                        <button v-if="isAdmin && task.is_running" @click="stopTask(task)" class="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-rose-50 text-rose-600 hover:bg-rose-100 text-xs font-bold transition-colors border border-rose-100">
                            <span class="relative flex h-2 w-2">
                              <span class="relative inline-flex rounded-sm h-2 w-2 bg-rose-500"></span>
                            </span>
                            停止
                        </button>
                        <button v-else-if="isAdmin" @click="runNow(task)" class="text-indigo-600 hover:text-indigo-700 text-xs font-bold bg-indigo-50 hover:bg-indigo-100 px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1">
                             立即运行 &rarr;
                        </button>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <!-- Pagination / Footer (Optional) -->
    <div class="mt-8">
        <!-- Placeholder for pagination -->
    </div>

    <TaskEditModal :isOpen="isModalOpen" :task="currentTask" @close="isModalOpen = false" @saved="refresh" />
    
    <!-- Toast Notification -->
    <div v-if="toast.show" class="fixed top-24 right-6 z-[100] animate-fade-in-right">
        <div class="bg-white border-l-4 rounded-lg shadow-2xl p-4 flex items-center gap-3 min-w-[300px]"
             :class="toast.type === 'error' ? 'border-rose-500' : (toast.type === 'warning' ? 'border-amber-500' : 'border-indigo-500')">
            <!-- Icon -->
            <div class="p-1 rounded-full" :class="toast.type === 'error' ? 'bg-rose-100 text-rose-600' : (toast.type === 'warning' ? 'bg-amber-100 text-amber-600' : 'bg-indigo-100 text-indigo-600')">
                 <RefreshCwIcon v-if="toast.type !== 'error'" class="w-5 h-5" :class="{'animate-spin': toast.type === 'info'}"/>
                 <span v-else class="text-xl font-bold">!</span>
            </div>
            <div>
                <h4 class="font-bold text-slate-800 text-sm">{{ toast.title }}</h4>
                <p class="text-xs text-slate-500 font-medium">{{ toast.message }}</p>
            </div>
        </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, reactive } from 'vue'
import axios from 'axios'
import { RefreshCwIcon, PlusIcon, GlobeIcon, MoreHorizontalIcon, SettingsIcon } from 'lucide-vue-next'
import TaskEditModal from '../components/TaskEditModal.vue'
import { isAdmin } from '../utils/auth'

const tasks = ref([])
const loading = ref(false)
const isModalOpen = ref(false)
const currentTask = ref(null)

let pollTimer = null

// Toast State
const toast = reactive({ show: false, message: '', title: '', type: 'info' })
const showToast = (title, msg, type='info') => {
    toast.title = title
    toast.message = msg
    toast.type = type
    toast.show = true
    setTimeout(() => toast.show = false, 3000)
}

const newsSpiders = ['sgs', 'ul', 'ntek'] 
const isNewsSpiderStr = (id) => newsSpiders.some(k => id === k || id.startsWith(k + '_'))
const isSGS = (id) => id === 'sgs' || id.startsWith('sgs_')
const isUL = (id) => id === 'ul' || id.startsWith('ul_')
const isNTEK = (id) => id === 'ntek' || id.startsWith('ntek_')

const refresh = async (silent = false) => {
    if (!silent) loading.value = true
    try {
        const res = await axios.get('/api/tasks')
        tasks.value = res.data.filter(t => isNewsSpiderStr(t.spider_id))
    } catch(e) { console.error(e) } finally { if (!silent) loading.value = false }
}

const runNow = async (task) => {
    if (!isAdmin.value) return
    // Immediate Feedback
    showToast('任务启动中', `正在请求启动 ${task.name}...`, 'info')
    
    try { 
        await axios.post(`/api/tasks/${task.id}/run`) 
        showToast('启动成功', `任务 ${task.name} 已加入运行队列`, 'success')
        refresh(true) 
    } catch(e) { 
        showToast('启动失败', e.message, 'error')
    }
}

const stopTask = async (task) => {
   if (!isAdmin.value) return
   // Immediate Feedback
   showToast('请求停止', `正在尝试停止 ${task.name}...`, 'warning')
   
   try { 
       await axios.post(`/api/tasks/${task.id}/stop`)
       showToast('操作成功', `已发送停止信号`, 'success')
       setTimeout(() => refresh(true), 500)
   } 
   catch(e) { showToast('停止失败', e.message, 'error') }
}

const editTask = (task) => {
    if (!isAdmin.value) return
    currentTask.value = task
    isModalOpen.value = true
}

onMounted(() => {
    refresh()
    pollTimer = setInterval(() => refresh(true), 2000)
})

onUnmounted(() => {
    if(pollTimer) clearInterval(pollTimer)
})
</script>
