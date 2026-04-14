<template>
  <div>
    <!-- Header -->
    <div class="sm:flex sm:justify-between sm:items-center mb-6">
        <div class="mb-4 sm:mb-0">
            <h1 class="text-2xl md:text-3xl text-slate-800 font-bold">医疗爬虫调度平台</h1>
            <p class="text-sm text-slate-500 mt-1">管理各国家/地区的医疗器械与体外诊断法规数据采集器。</p>
        </div>
        <div class="grid grid-flow-col sm:auto-cols-max justify-start sm:justify-end gap-2">
            <button @click="refresh" class="btn-mosaic-secondary">
                <RefreshCwIcon class="w-4 h-4 text-slate-500" :class="{'animate-spin': loading}"/>
                <span class="hidden xs:block ml-2">刷新状态</span>
            </button>
        </div>
    </div>

    <!-- Top Tabs Navigation -->
    <div class="mb-8 border-b border-slate-200">
        <nav class="-mb-px flex space-x-8" aria-label="Tabs">
            <button 
                v-for="tab in tabs" 
                :key="tab.id"
                @click="activeTab = tab.id"
                class="whitespace-nowrap py-4 px-1 border-b-2 font-bold text-sm sm:text-base transition-colors duration-200"
                :class="activeTab === tab.id ? 'border-blue-600 text-blue-600' : 'border-transparent text-slate-500 hover:text-slate-700 hover:border-slate-300'"
            >
                {{ tab.name }}
            </button>
        </nav>
    </div>

    <!-- View: Crawlers Management -->
    <div v-if="activeTab === 'crawlers'">

    <!-- Region Filters -->
    <div class="mb-6 overflow-x-auto pb-2 no-scrollbar">
        <div class="flex space-x-2">
            <button 
                v-for="region in regions" 
                :key="region.id"
                @click="activeRegion = region.id"
                class="px-5 py-2 rounded-full font-bold text-sm whitespace-nowrap transition-all duration-200 border flex items-center gap-2"
                :class="activeRegion === region.id ? 'bg-[#5c55de] text-white shadow-md border-[#5c55de]' : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50 hover:text-slate-900'"
            >
                {{ region.name }}
                <span class="text-[11px] px-2 py-0.5 rounded-full font-black tabular-nums"
                      :class="activeRegion === region.id ? 'bg-white/20 text-white' : 'bg-slate-100 text-slate-500'">
                    {{ getRegionTaskCount(region.id) }}
                </span>
            </button>
        </div>
    </div>

    <!-- Cards Grid -->
    <div class="grid grid-cols-12 gap-6">
        <div v-for="task in filteredTasks" :key="task.id" class="col-span-full sm:col-span-6 xl:col-span-4 bg-white shadow-sm hover:shadow-md transition-shadow duration-300 rounded-xl border border-slate-200 overflow-hidden relative">
            <div class="flex flex-col h-full bg-white">
                <!-- Header Area -->
                <div class="p-5 border-b border-slate-100 flex justify-between items-start">
                    <h2 class="text-lg font-bold text-slate-800 tracking-tight">{{ task.name }}</h2>
                    <!-- Checkbox Placeholder -->
                    <div class="w-5 h-5 border border-slate-300 rounded bg-white"></div>
                </div>

                <!-- Body Area -->
                <div class="p-5 grow flex flex-col">
                    <!-- Tags -->
                    <div class="flex gap-2 mb-4 text-xs font-bold font-mono">
                        <span class="px-2.5 py-1 text-blue-600 bg-blue-50 border border-blue-200 rounded-md">{{ getRegionTag(task.spider_id) }}</span>
                        <span class="px-2.5 py-1 text-slate-600 bg-slate-50 border border-slate-200 rounded-md">{{ getTypeTag(task.spider_id) }}</span>
                    </div>

                    <!-- Description -->
                    <p class="text-[14px] text-slate-500 font-medium mb-6 line-clamp-2 leading-relaxed tracking-wide">
                        {{ task.description || task.name }}
                    </p>

                    <!-- Status & Success Rate -->
                    <div class="mt-auto flex justify-between items-center whitespace-nowrap">
                        <span class="px-3 py-1 text-[11px] font-bold tracking-widest rounded-md border shadow-sm flex items-center justify-center gap-1.5"
                              :class="task.is_running ? 'text-emerald-600 bg-emerald-50 border-emerald-200 shadow-[0_0_8px_rgba(16,185,129,0.2)]' : (task.enabled ? 'text-slate-600 border-slate-200 bg-white' : 'text-slate-400 border-slate-100 bg-slate-50/50')">
                            <RefreshCwIcon v-if="task.is_running" class="w-3 h-3 animate-spin text-emerald-500" />
                            {{ task.is_running ? 'RUNNING' : (task.enabled ? 'READY' : 'DISABLED') }}
                        </span>
                        
                        <div class="flex items-center gap-2">
                            <span class="text-[11px] font-black text-indigo-500 bg-indigo-50 border border-indigo-100 px-2 py-1 rounded shadow-sm">
                                数据: {{ task.data_count || 0 }}
                            </span>
                            <span class="text-[11px] font-bold text-slate-500 bg-slate-50 border border-slate-200 px-2 py-1 rounded shadow-sm">
                                成功率: {{ formatSuccessRate(task.success_rate) }}
                            </span>
                        </div>
                    </div>
                </div>

                <!-- Footer / Actions -->
                <div class="px-4 py-4 border-t border-slate-100 bg-slate-50/30 flex justify-start items-center gap-3">
                    <template v-if="isAdmin">
                    <button @click="editTask(task)" class="flex items-center justify-center px-2 py-1.5 text-sm font-bold text-blue-600 hover:text-blue-700 hover:bg-blue-50/50 transition-colors rounded-lg bg-transparent">
                        <SettingsIcon class="w-4 h-4 mr-1"/> 配置预设
                    </button>
                    <button class="flex items-center justify-center px-4 py-1.5 text-sm font-bold text-slate-700 bg-white border border-slate-200 hover:bg-slate-50 transition-colors rounded-[8px] shadow-sm">
                        测 试
                    </button>
                    <button v-if="task.is_running" @click="stopTask(task)" class="flex items-center justify-center px-4 py-1.5 text-sm font-black tracking-widest text-red-600 bg-red-50 hover:bg-red-100 border border-red-200 transition-colors rounded-[8px] shadow-sm">
                        停 止
                    </button>
                    <button v-else @click="runNow(task)" class="flex items-center justify-center px-4 py-1.5 text-sm font-bold text-white bg-[#1b73ff] hover:bg-[#155bd5] transition-colors rounded-[8px] shadow-sm shadow-blue-500/20">
                        执 行
                    </button>
                    </template>
                </div>
            </div>
        </div>
    </div>
    </div> <!-- END VIEW: CRAWLERS -->

    <!-- View: Real-time Monitoring -->
    <div v-else-if="activeTab === 'monitor'">
        <div class="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
            <div class="px-6 py-5 border-b border-slate-100 bg-slate-50/50 flex justify-between items-center">
                <h3 class="font-bold text-lg text-slate-800">运行状态 (并发监控)</h3>
                <span class="px-3 py-1 bg-emerald-50 text-emerald-600 font-bold text-xs rounded-full border border-emerald-200">
                    {{ runningTasks.length }} 个活跃进程
                </span>
            </div>
            
            <div class="p-6">
                <!-- Empty State -->
                <div v-if="runningTasks.length === 0" class="text-center py-10">
                    <div class="inline-flex items-center justify-center w-16 h-16 rounded-full bg-slate-100 mb-4">
                        <PlayIcon class="w-6 h-6 text-slate-400" />
                    </div>
                    <h3 class="text-slate-800 font-bold text-lg mb-1">当前无运行中的爬虫进程</h3>
                    <p class="text-slate-500 text-sm">请从“爬虫管理”页面执行任务。并发调度的多线程爬虫将会在此处全局展示。</p>
                </div>

                <!-- Running Tasks List -->
                <div v-else class="space-y-4">
                    <div v-for="task in runningTasks" :key="'run_'+task.id" class="flex flex-col sm:flex-row sm:items-center justify-between p-4 rounded-xl border border-indigo-100 bg-indigo-50/30 transition-all">
                        <div class="flex items-center mb-3 sm:mb-0">
                            <!-- Ping Animation Marker -->
                            <div class="relative flex h-3 w-3 mr-4 shrink-0">
                              <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                              <span class="relative inline-flex rounded-full h-3 w-3 bg-emerald-500"></span>
                            </div>
                            <div>
                                <h4 class="font-bold text-slate-800">{{ task.name }}</h4>
                                <div class="text-xs text-slate-500 mt-1 flex items-center gap-2">
                                    <span class="font-mono bg-white px-1.5 py-0.5 rounded border border-slate-200 text-indigo-600 shadow-sm">PID: {{ task.pid || 'N/A' }}</span>
                                    <span class="truncate max-w-[200px] sm:max-w-md">{{ task.description }}</span>
                                </div>
                            </div>
                        </div>
                        
                        <div class="flex items-center justify-end gap-3 sm:w-auto w-full border-t sm:border-t-0 border-indigo-100 sm:pt-0 pt-3">
                            <span class="text-xs font-bold text-emerald-600 bg-emerald-100 px-3 py-1.5 rounded-lg border border-emerald-200 shadow-sm whitespace-nowrap">
                                正在采集数据...
                            </span>
                            <button v-if="isAdmin" @click="stopTask(task)" class="btn-mosaic-secondary !py-1.5 !px-4 !text-sm !text-red-600 !border-red-200 hover:!bg-red-50 !rounded-lg bg-white shadow-sm whitespace-nowrap">
                                强制停止
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <TaskEditModal :isOpen="isModalOpen" :task="currentTask" @close="isModalOpen = false" @saved="refresh" />
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, computed } from 'vue'
import axios from 'axios'
import { RefreshCwIcon, GlobeIcon, MoreHorizontalIcon, SettingsIcon, PlayIcon } from 'lucide-vue-next'
import TaskEditModal from '../../components/TaskEditModal.vue'
import { isAdmin } from '../../utils/auth'

const tasks = ref([])
const loading = ref(false)
const isModalOpen = ref(false)
const currentTask = ref(null)
let pollInterval = null

const activeTab = ref('crawlers')
const tabs = [
    { id: 'crawlers', name: '爬虫管理' },
    { id: 'monitor', name: '实时监控' }
]

const activeRegion = ref('ALL')
const regions = [
    { id: 'ALL', name: '所有地区 (All)' },
    { id: 'US', name: '美国 (US)' },
    { id: 'EU', name: '欧盟 (EU)' },
    { id: 'CN', name: '中国 (CN)' },
    { id: 'JP', name: '日本 (JP)' },
    { id: 'KR', name: '韩国 (KR)' },
    { id: 'TW', name: '台湾地区 (TW)' }
]

const newsSpiders = ['sgs', 'ul', 'ntek']
const isNewsSpiderStr = (id) => newsSpiders.some(k => id === k || id.startsWith(k + '_'))

const filteredTasks = computed(() => {
    if (activeRegion.value === 'ALL') {
        return tasks.value
    }
    return tasks.value.filter(t => getRegionTag(t.spider_id) === activeRegion.value)
})

const refresh = async (silent = false) => {
    if (!silent) loading.value = true
    try {
        const res = await axios.get('/api/tasks')
        // Filter OUT news spiders
        tasks.value = res.data.filter(t => !isNewsSpiderStr(t.spider_id))
    } catch(e) { console.error(e) } finally { if (!silent) loading.value = false }
}

const runNow = async (task) => {
    if (!isAdmin.value) return
    try { 
        await axios.post(`/api/tasks/${task.id}/run`)
        refresh(true) // Refresh to update state to running immediately
    } catch(e) { alert('任务启动失败') }
}

const stopTask = async (task) => {
    if (!isAdmin.value) return
    if(!confirm(`确认强制停止运行中的爬虫: ${task.name}? (如果是强行终止可能导致中间数据未提交)`)) return
    try {
        await axios.post(`/api/tasks/${task.id}/stop`)
        refresh(true)
    } catch(e) { alert('强制停止请求失败') }
}

const runningTasks = computed(() => {
    return tasks.value.filter(t => t.is_running === true)
})

const editTask = (task) => {
    if (!isAdmin.value) return
    currentTask.value = task
    isModalOpen.value = true
}

const getRegionTag = (spider_id) => {
    const parts = spider_id.split('_')
    const region = parts[0].toUpperCase()
    return region
}

const getRegionTaskCount = (regionId) => {
    if (regionId === 'ALL') {
        return tasks.value.length
    }
    return tasks.value.filter(t => getRegionTag(t.spider_id) === regionId).length
}

const getTypeTag = (spider_id) => {
    let type = spider_id.replace(/^(us|eu|cn|jp|kr|tw)_/, '')
    // remove some prefixes like pmda, mfds, tfda, fda
    type = type.replace(/^(fda|pmda|mfds|tfda)_/, '')
    return type.toUpperCase()
}

const formatSuccessRate = (value) => {
    if (value === null || value === undefined) return '--'
    const num = Number(value || 0)
    return `${num.toFixed(1)}%`
}

onMounted(() => {
    refresh()
    pollInterval = setInterval(() => { refresh(true) }, 3000)
})

onUnmounted(() => {
    if (pollInterval) clearInterval(pollInterval)
})
</script>
