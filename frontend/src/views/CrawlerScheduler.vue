<template>
  <div>
    <!-- Header -->
    <div class="sm:flex sm:justify-between sm:items-center mb-8">
        <div class="mb-4 sm:mb-0">
            <h1 class="text-2xl md:text-3xl text-slate-800 font-bold">爬虫调度平台</h1>
            <p class="text-sm text-slate-500 mt-1">管理全球法规数据采集器。</p>
        </div>
        <div class="grid grid-flow-col sm:auto-cols-max justify-start sm:justify-end gap-2">
            <button @click="refresh" class="btn-mosaic-secondary">
                <RefreshCwIcon class="w-4 h-4 text-slate-500" :class="{'animate-spin': loading}"/>
                <span class="hidden xs:block ml-2">刷新状态</span>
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
                            <div class="w-10 h-10 rounded-full flex items-center justify-center shrink-0 mr-3 bg-indigo-50">
                                <GlobeIcon class="w-5 h-5 text-indigo-500"/>
                            </div>
                            <div>
                                <h2 class="text-lg font-semibold text-slate-800 truncate leading-tight">{{ task.name }}</h2>
                                <div class="text-xs text-slate-400 font-mono mt-0.5">{{ task.spider_id }}</div>
                            </div>
                        </div>
                    </header>
                    <!-- Menu Button (Placeholder) -->
                    <button class="text-slate-400 hover:text-slate-500 rounded-full">
                        <span class="sr-only">菜单</span>
                        <MoreHorizontalIcon class="w-5 h-5"/>
                    </button>
                </div>
                
                <div class="grow mt-4 mb-4">
                    <div class="grid grid-cols-2 gap-4">
                        <div class="bg-slate-50 p-2 rounded-lg border border-slate-100">
                            <div class="text-[10px] uppercase font-bold text-slate-400 mb-1">频次</div>
                            <div class="text-sm font-mono font-medium text-slate-700">{{ task.cron_expression }}</div>
                        </div>
                        <div class="bg-slate-50 p-2 rounded-lg border border-slate-100">
                            <div class="text-[10px] uppercase font-bold text-slate-400 mb-1">状态</div>
                            <div class="text-sm font-medium" :class="task.enabled ? 'text-emerald-500' : 'text-slate-400'">
                                {{ task.enabled ? '已启用' : '已禁用' }}
                            </div>
                        </div>
                    </div>
                </div>

                <div class="border-t border-slate-100 pt-5 flex justify-end items-center gap-3">
                    <template v-if="isAdmin">
                    <button @click="editTask(task)" class="btn-mosaic-secondary !py-1.5 !px-3 !text-xs !rounded-lg">
                        <SettingsIcon class="w-3 h-3 mr-1"/> 检查逻辑
                    </button>
                    <button @click="runNow(task)" class="btn-mosaic-secondary !py-1.5 !px-3 !text-xs !text-indigo-600 !border-indigo-100 hover:!bg-indigo-50 !rounded-lg">
                        <PlayIcon class="w-3 h-3 mr-1"/> 运行
                    </button>
                    </template>
                </div>
            </div>
        </div>
    </div>

    <TaskEditModal :isOpen="isModalOpen" :task="currentTask" @close="isModalOpen = false" @saved="refresh" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import { RefreshCwIcon, GlobeIcon, MoreHorizontalIcon, SettingsIcon, PlayIcon } from 'lucide-vue-next'
import TaskEditModal from '../components/TaskEditModal.vue'
import { isAdmin } from '../utils/auth'

const tasks = ref([])
const loading = ref(false)
const isModalOpen = ref(false)
const currentTask = ref(null)

const newsSpiders = ['sgs', 'ul', 'ntek']
const isNewsSpiderStr = (id) => newsSpiders.some(k => id === k || id.startsWith(k + '_'))

const refresh = async () => {
    loading.value = true
    try {
        const res = await axios.get('/api/tasks')
        // Filter OUT news spiders
        tasks.value = res.data.filter(t => !isNewsSpiderStr(t.spider_id))
    } catch(e) { console.error(e) } finally { loading.value = false }
}

const runNow = async (task) => {
    if (!isAdmin.value) return
    if(!confirm(`启动抓取任务 ${task.name}?`)) return
    try { await axios.post(`/api/tasks/${task.id}/run`) } catch(e) { alert('任务启动失败') }
}

const editTask = (task) => {
    if (!isAdmin.value) return
    currentTask.value = task
    isModalOpen.value = true
}

onMounted(refresh)
</script>
