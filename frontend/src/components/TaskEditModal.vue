<template>
  <div v-if="isOpen" class="fixed inset-0 z-50 overflow-y-auto font-sans" role="dialog" aria-modal="true">
    <!-- Backdrop -->
    <div class="fixed inset-0 bg-slate-900/40 backdrop-blur-sm transition-opacity" @click="close"></div>

    <div class="flex min-h-screen items-center justify-center p-4">
      <div 
        class="bg-white rounded-[2rem] shadow-2xl overflow-hidden transform transition-all sm:max-w-xl sm:w-full border border-white/60"
        @click.stop
      >
        <!-- Header -->
        <div class="px-8 py-6 border-b border-slate-100 flex justify-between items-center">
            <div class="flex items-center gap-3">
                <div class="w-10 h-10 rounded-full bg-indigo-50 flex items-center justify-center text-indigo-600">
                    <SettingsIcon class="w-5 h-5"/>
                </div>
                <h3 class="text-xl font-bold text-slate-800 tracking-tight">编辑定时任务</h3>
            </div>
            <button @click="close" class="w-8 h-8 rounded-full bg-slate-50 flex items-center justify-center text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-all">
                <XIcon class="w-4 h-4"/>
            </button>
        </div>

        <!-- Body -->
        <div class="px-8 py-8 space-y-6 max-h-[70vh] overflow-y-auto custom-scrollbar">
            
            <!-- Task Name -->
            <div class="grid grid-cols-12 gap-4 items-center">
                <label class="col-span-3 text-sm font-bold text-slate-500 text-right pr-2">任务名称</label>
                <div class="col-span-9">
                    <input v-model="form.name" type="text" class="w-full px-4 py-3 bg-slate-50 border-none rounded-xl focus:ring-2 focus:ring-indigo-100 transition-all font-bold text-slate-700 text-sm placeholder-slate-300" placeholder="例如：SGS新闻爬虫" />
                </div>
            </div>

             <!-- Spider ID (Read-only) -->
            <div class="grid grid-cols-12 gap-4 items-center">
                <label class="col-span-3 text-sm font-bold text-slate-500 text-right pr-2">爬虫类型</label>
                <div class="col-span-9">
                    <div class="w-full px-4 py-3 bg-slate-50/50 border border-slate-100 border-dashed rounded-xl text-sm font-mono text-slate-400 flex items-center justify-between">
                        <span>{{ form.spider_id }}</span>
                        <span class="text-xs bg-slate-200 text-slate-500 px-2 py-0.5 rounded">不可更改</span>
                    </div>
                </div>
            </div>

           <!-- CRON -->
           <div class="grid grid-cols-12 gap-4 items-start">
                <label class="col-span-3 text-sm font-bold text-slate-500 text-right pr-2 pt-3">执行时间 <span class="text-rose-500">*</span></label>
                <div class="col-span-9 space-y-4">
                    
                    <!-- Frequency Mode Tabs -->
                    <div class="bg-slate-100 p-1 rounded-xl flex">
                        <button 
                            v-for="mode in modes" :key="mode.value"
                            @click="setMode(mode.value)"
                            type="button"
                            class="flex-1 py-1.5 rounded-lg text-xs font-bold transition-all relative z-10"
                            :class="scheduleMode === mode.value ? 'bg-white text-indigo-600 shadow-sm ring-1 ring-black/5' : 'text-slate-500 hover:text-slate-700'"
                        >
                            {{ mode.label }}
                        </button>
                    </div>

                    <!-- Dynamic Controls -->
                    <div v-if="scheduleMode !== 'custom'" class="bg-slate-50 rounded-xl p-4 border border-slate-100 space-y-4 animate-in fade-in slide-in-from-top-2 duration-200">
                        
                        <!-- Time Picker (Always visible for simplified modes) -->
                        <div class="flex items-center justify-between">
                            <span class="text-xs font-bold text-slate-500">执行时间</span>
                            <input 
                                v-model="timeValue" 
                                type="time" 
                                class="px-3 py-1.5 bg-white border border-slate-200 rounded-lg text-sm font-bold text-slate-700 focus:ring-2 focus:ring-indigo-100 focus:border-indigo-300 outline-none"
                            />
                        </div>

                        <!-- Weekly: Day Selector -->
                        <div v-if="scheduleMode === 'weekly'" class="space-y-2">
                             <span class="text-xs font-bold text-slate-500 block">重复周期</span>
                             <div class="flex justify-between gap-1">
                                <button
                                    v-for="(day, idx) in weekDays" :key="day"
                                    @click="toggleWeekDay(idx + 1)"
                                    type="button"
                                    class="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold transition-all border"
                                    :class="selectedWeekdays.includes(idx + 1) ? 'bg-indigo-600 text-white border-indigo-600 shadow-md transform scale-105' : 'bg-white text-slate-400 border-slate-200 hover:border-indigo-200'"
                                >
                                    {{ day }}
                                </button>
                             </div>
                        </div>

                         <!-- Monthly: Day Selector -->
                        <div v-if="scheduleMode === 'monthly'" class="flex items-center justify-between">
                             <span class="text-xs font-bold text-slate-500">每月日期</span>
                             <div class="flex items-center gap-2">
                                <span class="text-sm font-bold text-slate-600">每月</span>
                                <input 
                                    v-model="selectedMonthDay" 
                                    type="number" min="1" max="31"
                                    class="w-16 px-2 py-1.5 bg-white border border-slate-200 rounded-lg text-sm font-bold text-center text-slate-700 focus:ring-2 focus:ring-indigo-100 focus:border-indigo-300 outline-none"
                                />
                                <span class="text-sm font-bold text-slate-600">日</span>
                             </div>
                        </div>

                    </div>

                    <!-- Result Preview (Raw Input) -->
                    <div class="relative group">
                         <div class="absolute -top-2.5 left-3 bg-white px-1 z-10" v-if="scheduleMode !== 'custom'">
                            <span class="text-[10px] font-bold text-indigo-400 uppercase tracking-wider">Generated CRON</span>
                        </div>
                        <input 
                            v-model="form.cron_expression" 
                            type="text" 
                            :readonly="scheduleMode !== 'custom'"
                            class="w-full pl-10 pr-4 py-3 bg-white border-2 rounded-xl transition-all font-mono text-indigo-600 font-bold text-sm placeholder-slate-300"
                            :class="scheduleMode !== 'custom' ? 'border-indigo-50 bg-indigo-50/20 text-slate-500' : 'border-slate-100 focus:ring-2 focus:ring-indigo-100 focus:border-indigo-300'" 
                        />
                        <ClockIcon class="absolute left-3.5 top-3.5 w-4 h-4 text-slate-400"/>
                    </div>
                    
                    <!-- Visual Indicators Bubbles -->
                    <div class="flex gap-4 px-1" v-if="scheduleMode === 'custom'">
                        <div v-for="(tag, index) in ['分', '时', '日', '月', '周']" :key="tag" class="flex flex-col items-center gap-1">
                            <div class="w-8 h-8 rounded-full bg-slate-100 flex items-center justify-center text-slate-400 font-bold text-[10px]">
                                {{ tag }}
                            </div>
                        </div>
                    </div>
                </div>
            </div>

          <!-- Keywords -->
           <div class="grid grid-cols-12 gap-4 items-center">
                <label class="col-span-3 text-sm font-bold text-slate-500 text-right pr-2">搜索关键词</label>
                <div class="col-span-9">
                    <input v-model="form.keywords" type="text" class="w-full px-4 py-3 bg-slate-50 border-none rounded-xl focus:ring-2 focus:ring-indigo-100 transition-all font-bold text-slate-700 text-sm placeholder-slate-300" placeholder="多个关键词请用逗号分隔..." />
                </div>
            </div>

            <!-- Max Records -->
           <div class="grid grid-cols-12 gap-4 items-center">
                <label class="col-span-3 text-sm font-bold text-slate-500 text-right pr-2">最大记录数</label>
                <div class="col-span-9">
                    <input v-model="form.max_records" type="number" class="w-full px-4 py-3 bg-slate-50 border-none rounded-xl focus:ring-2 focus:ring-indigo-100 transition-all font-bold text-slate-700 text-sm placeholder-slate-300" placeholder="默认 100" />
                </div>
            </div>

            <!-- Description -->
           <div class="grid grid-cols-12 gap-4 items-start">
                <label class="col-span-3 text-sm font-bold text-slate-500 text-right pr-2 pt-3">任务描述</label>
                <div class="col-span-9">
                    <textarea v-model="form.description" rows="3" class="w-full px-4 py-3 bg-slate-50 border-none rounded-xl focus:ring-2 focus:ring-indigo-100 transition-all font-bold text-slate-700 text-sm placeholder-slate-300 resize-none" placeholder="关于此任务的备注说明..."></textarea>
                </div>
            </div>

          <!-- Status Toggle -->
          <div class="grid grid-cols-12 gap-4 items-center py-2">
              <label class="col-span-3 text-sm font-bold text-slate-500 text-right pr-2">启用任务</label>
              <div class="col-span-9 flex items-center">
                  <div class="form-switch">
                      <input type="checkbox" id="switch-1" class="sr-only" v-model="form.enabled" />
                      <label class="bg-slate-200 w-12 h-7" :class="{'!bg-indigo-500': form.enabled}" for="switch-1">
                          <span class="bg-white shadow-sm w-5 h-5 mt-1 ml-1" aria-hidden="true"></span>
                          <span class="sr-only">Switch label</span>
                      </label>
                  </div>
                  <span class="ml-3 text-sm font-bold" :class="form.enabled ? 'text-indigo-600' : 'text-slate-400'">{{ form.enabled ? '已开启' : '已暂停' }}</span>
              </div>
          </div>
        </div>

        <!-- Footer -->
        <div class="px-8 py-6 bg-slate-50/50 border-t border-slate-100 flex justify-end gap-3">
            <button @click="close" class="px-6 py-2.5 rounded-xl border border-slate-200 text-slate-500 font-bold hover:bg-slate-100 transition-colors text-sm">取消</button>
            <button @click="save" class="px-6 py-2.5 rounded-xl bg-indigo-600 text-white font-bold hover:bg-indigo-500 shadow-lg shadow-indigo-200 transition-all transform active:scale-95 text-sm flex items-center disabled:opacity-50 disabled:scale-100" :disabled="saving">
                 <LoaderIcon v-if="saving" class="w-4 h-4 animate-spin mr-2" />
                 <span>{{ saving ? '保存中...' : '确定保存' }}</span>
            </button>
        </div>

      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, reactive } from 'vue'
import { XIcon, LoaderIcon, SettingsIcon, ClockIcon } from 'lucide-vue-next'
import axios from 'axios'

const props = defineProps({
  isOpen: Boolean,
  task: Object
})

const emit = defineEmits(['close', 'saved'])

// Schedule Logic
const modes = [
    { label: '每天', value: 'daily' },
    { label: '每周', value: 'weekly' },
    { label: '每月', value: 'monthly' },
    { label: '自定义', value: 'custom' }
]
const weekDays = ['一', '二', '三', '四', '五', '六', '日']

const scheduleMode = ref('daily')
const timeValue = ref('08:00')
const selectedWeekdays = ref([1])
const selectedMonthDay = ref(1)
const isParsing = ref(false)

const setMode = (mode) => {
    scheduleMode.value = mode
    // When switching to custom, keep current value.
    // When switching FROM custom to simple, current params (defaults) will trigger generation.
}

const toggleWeekDay = (day) => {
    const idx = selectedWeekdays.value.indexOf(day)
    if (idx === -1) {
        selectedWeekdays.value.push(day)
    } else {
        // Prevent empty selection if possible, or allow it (cron '*'?) No, cron needs at least one.
        if (selectedWeekdays.value.length > 1) {
            selectedWeekdays.value.splice(idx, 1)
        }
    }
    selectedWeekdays.value.sort()
}

const generateCron = () => {
    if (scheduleMode.value === 'custom' || isParsing.value) return

    if (!timeValue.value) return 
    const [h, m] = timeValue.value.split(':').map(Number)
    const min = m || 0
    const hour = h || 0

    let cron = ''
    if (scheduleMode.value === 'daily') {
        cron = `${min} ${hour} * * *`
    } else if (scheduleMode.value === 'weekly') {
        const days = selectedWeekdays.value.join(',')
        cron = `${min} ${hour} * * ${days}`
    } else if (scheduleMode.value === 'monthly') {
        cron = `${min} ${hour} ${selectedMonthDay.value} * *`
    }

    form.cron_expression = cron
}

const parseCron = (expr) => {
    if (!expr) return
    isParsing.value = true
    try {
        const parts = expr.trim().split(/\s+/)
        if (parts.length !== 5) {
            scheduleMode.value = 'custom'
            return
        }

        const [min, hour, dom, month, dow] = parts

        // Check Daily: m h * * *
        if (dom === '*' && month === '*' && dow === '*') {
            scheduleMode.value = 'daily'
            timeValue.value = `${String(hour).padStart(2, '0')}:${String(min).padStart(2, '0')}`
        } 
        // Check Weekly: m h * * dow (dow != *)
        else if (dom === '*' && month === '*' && dow !== '*') {
            scheduleMode.value = 'weekly'
            timeValue.value = `${String(hour).padStart(2, '0')}:${String(min).padStart(2, '0')}`
            // dow can be "1" or "1,3"
            selectedWeekdays.value = dow.split(',').map(Number).filter(n => !isNaN(n))
        }
        // Check Monthly: m h dom * * (dom != *)
        else if (dom !== '*' && month === '*' && dow === '*') {
            scheduleMode.value = 'monthly'
            timeValue.value = `${String(hour).padStart(2, '0')}:${String(min).padStart(2, '0')}`
            selectedMonthDay.value = Number(dom)
        }
        else {
            scheduleMode.value = 'custom'
        }
    } catch (e) {
        scheduleMode.value = 'custom'
    } finally {
        isParsing.value = false
    }
}

// Watchers
watch([timeValue, selectedWeekdays, selectedMonthDay, scheduleMode], () => {
    generateCron()
}, { deep: true })

const saving = ref(false)
const form = reactive({
    name: '',
    spider_id: '',
    cron_expression: '',
    keywords: '',
    max_records: 100,
    description: '',
    enabled: true
})

watch(() => props.task, (newVal) => {
    if (newVal) {
        form.name = newVal.name
        form.spider_id = newVal.spider_id
        form.cron_expression = newVal.cron_expression
        form.keywords = newVal.keywords
        form.max_records = newVal.max_records || 100
        form.description = newVal.description || ''
        form.enabled = newVal.enabled
        
        // Parse initial cron
        parseCron(newVal.cron_expression)
    }
}, { immediate: true })

const close = () => emit('close')

const save = async () => {
    saving.value = true
    try {
        await axios.put(`/api/tasks/${props.task.id}`, {
            name: form.name,
            cron_expression: form.cron_expression,
            keywords: form.keywords,
            max_records: Number(form.max_records),
            description: form.description,
            enabled: form.enabled
        })
        emit('saved')
        close()
    } catch (e) {
        alert("Failed to save: " + e.message)
    } finally {
        saving.value = false
    }
}
</script>

<style scoped>
/* Custom Scrollbar for modal content */
.custom-scrollbar::-webkit-scrollbar {
  width: 6px;
}
.custom-scrollbar::-webkit-scrollbar-track {
  background: transparent;
}
.custom-scrollbar::-webkit-scrollbar-thumb {
  background-color: #cbd5e1;
  border-radius: 20px;
}

/* Custom Switch Style */
.form-switch {
    @apply relative inline-flex shrink-0 border-2 border-transparent rounded-full cursor-pointer transition-colors ease-in-out duration-200 focus:outline-none;
}
.form-switch label {
    @apply block overflow-hidden rounded-full cursor-pointer transition-colors duration-200 ease-in-out border-0;
}
.form-switch span[aria-hidden="true"] {
    @apply absolute top-0 left-0 inline-block rounded-full transform ring-0 transition ease-in-out duration-200;
}
.form-switch input:checked + label span[aria-hidden="true"] {
    @apply translate-x-5;
}
</style>
