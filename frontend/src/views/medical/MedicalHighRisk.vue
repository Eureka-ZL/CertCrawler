<template>
  <div class="flex flex-col bg-white rounded-3xl shadow-sm border border-slate-100 overflow-visible">
    <div class="px-6 py-6 space-y-6">
      <div class="bg-white border border-slate-100 shadow-sm rounded-3xl p-6 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <div class="text-3xl font-black text-slate-800 tracking-tight">高风险数据管理</div>
          <div class="text-sm font-bold text-slate-400 mt-1">独立医疗高风险工作台，按分类查看与人工处置高风险数据。</div>
        </div>
        <div class="flex items-center gap-3">
          <div class="text-xs font-bold text-slate-400">最近更新：{{ formatDateTime(summary.last_updated || listLastUpdated) }}</div>
          <button
            @click="refreshAll"
            class="inline-flex items-center gap-2 px-5 py-3 rounded-2xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-black shadow-lg shadow-indigo-500/25 transition-colors"
          >
            <RefreshCwIcon class="w-4 h-4" :class="{ 'animate-spin': loadingSummary || loadingList }" />
            刷新数据
          </button>
        </div>
      </div>

      <div class="grid grid-cols-2 lg:grid-cols-4 xl:grid-cols-7 gap-4">
        <button
          v-for="card in summaryCards"
          :key="card.key"
          @click="selectModule(card.key)"
          class="bg-white border shadow-sm rounded-3xl p-5 text-left transition-all relative overflow-hidden group outline-none cursor-pointer hover:-translate-y-1 hover:shadow-md"
          :class="[
            activeModule === card.key 
              ? 'ring-2 ring-indigo-500 border-indigo-500 shadow-indigo-500/10' 
              : 'border-slate-100 hover:border-slate-300'
          ]"
        >
          <div class="flex items-center justify-between mb-4 relative z-10 hidden lg:flex">
            <div class="text-[11px] font-black uppercase tracking-[0.15em] transition-colors" :class="activeModule === card.key ? 'text-indigo-600' : 'text-slate-400 group-hover:text-slate-600'">{{ card.label }}</div>
            <component :is="card.icon" class="w-5 h-5 flex-shrink-0 opacity-80" :class="card.iconClass" />
          </div>
          <div class="flex items-center justify-between lg:block relative z-10">
            <div class="text-3xl font-black tracking-tight" :class="card.valueClass">{{ card.value }}</div>
            <div class="text-[13px] font-black text-slate-600 mt-1 lg:hidden">{{ card.label }}</div>
          </div>
          <div class="text-[11px] font-bold text-slate-400 mt-2 line-clamp-1 relative z-10 hidden lg:block" :title="card.hint">{{ card.hint }}</div>
          
          <div v-if="activeModule === card.key" class="absolute -right-6 -bottom-6 w-32 h-32 bg-indigo-50 rounded-full blur-3xl opacity-50 pointer-events-none"></div>
        </button>
      </div>

      <div class="bg-white border border-slate-100 shadow-sm rounded-3xl overflow-hidden">
        <div v-if="modules.length" class="p-6 space-y-4">
          <div class="grid grid-cols-1 md:grid-cols-2 2xl:grid-cols-[minmax(0,1.3fr)_240px_220px_140px] gap-3">
            <div class="relative">
              <SearchIcon class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
              <input
                v-model="filters.keyword"
                @keyup.enter="page = 1; fetchItems()"
                type="text"
                placeholder="搜索设备名称、摘要或正文"
                class="w-full pl-11 pr-4 py-3 rounded-2xl bg-slate-50 border border-transparent hover:border-indigo-100 focus:border-indigo-200 focus:ring-4 focus:ring-indigo-50 outline-none text-sm font-bold text-slate-600"
              />
            </div>

            <div class="relative">
              <select
                v-model="filters.source"
                @change="page = 1; fetchItems()"
                class="w-full appearance-none rounded-2xl bg-slate-50 border border-transparent hover:border-indigo-100 focus:border-indigo-200 focus:ring-4 focus:ring-indigo-50 outline-none px-4 py-3 text-sm font-bold text-slate-600"
              >
                <option value="">所有数据源</option>
                <option v-for="source in sourceOptions" :key="source" :value="source">
                  {{ formatSourceLabel(source) }}
                </option>
              </select>
              <ChevronDownIcon class="absolute right-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 pointer-events-none" />
            </div>

            <div class="relative">
              <select
                v-model="sortBy"
                @change="page = 1; fetchItems()"
                class="w-full appearance-none rounded-2xl bg-slate-50 border border-transparent hover:border-indigo-100 focus:border-indigo-200 focus:ring-4 focus:ring-indigo-50 outline-none px-4 py-3 text-sm font-bold text-slate-600"
              >
                <option v-for="option in sortOptions" :key="option.value" :value="option.value">
                  {{ option.label }}
                </option>
              </select>
              <ChevronDownIcon class="absolute right-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 pointer-events-none" />
            </div>

            <div class="relative">
              <select
                v-model.number="pageSize"
                @change="page = 1; fetchItems()"
                class="w-full appearance-none rounded-2xl bg-slate-50 border border-transparent hover:border-indigo-100 focus:border-indigo-200 focus:ring-4 focus:ring-indigo-50 outline-none px-4 py-3 text-sm font-bold text-slate-600"
              >
                <option :value="10">10 / 页</option>
                <option :value="20">20 / 页</option>
                <option :value="50">50 / 页</option>
              </select>
              <ChevronDownIcon class="absolute right-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 pointer-events-none" />
            </div>
          </div>

          <div class="rounded-3xl border border-slate-100 overflow-hidden">
            <div v-if="loadingList" class="p-16 text-center text-sm font-bold text-slate-400">
              <RefreshCwIcon class="w-6 h-6 animate-spin mx-auto mb-3 text-indigo-500" />
              正在加载高风险数据...
            </div>

            <template v-else-if="items.length">
              <div class="overflow-x-auto">
                <table class="min-w-full text-sm">
                  <thead class="bg-slate-50/80">
                    <tr class="text-left text-slate-400 font-black whitespace-nowrap">
                      <th class="px-5 py-4">风险等级</th>
                      <th class="px-5 py-4">设备名称</th>
                      <th class="px-5 py-4">接收日期</th>
                      <th class="px-5 py-4">备注</th>
                      <th class="px-5 py-4 text-right">操作</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr
                      v-for="item in items"
                      :key="item.id"
                      class="border-t border-slate-100 hover:bg-indigo-50/30 transition-colors"
                    >
                      <td class="px-5 py-4 align-top whitespace-nowrap">
                        <span class="inline-flex whitespace-nowrap rounded-full bg-rose-100 px-3 py-1 text-xs font-black text-rose-600 border border-rose-200">
                          高风险
                        </span>
                      </td>
                      <td class="px-5 py-4 align-top min-w-[260px]">
                        <div class="font-black text-slate-800 leading-snug">{{ item.device_name || item.title }}</div>
                        <div class="mt-2 flex flex-wrap gap-2">
                          <span class="inline-flex whitespace-nowrap rounded-full bg-indigo-50 px-3 py-1 text-xs font-bold text-indigo-600 border border-indigo-100">
                            {{ formatSourceLabel(item.source_agency) }}
                          </span>
                          <span v-if="item.country" class="inline-flex whitespace-nowrap rounded-full bg-slate-50 px-3 py-1 text-xs font-bold text-slate-500 border border-slate-100">
                            {{ item.country }}
                          </span>
                        </div>
                      </td>
                      <td class="px-5 py-4 align-top font-bold text-slate-500 whitespace-nowrap">{{ formatDate(item.received_date) }}</td>
                      <td class="px-5 py-4 align-top text-slate-500 min-w-[260px]">
                        <div class="line-clamp-2" :title="item.remark || item.analysis_reason || ''">
                          {{ item.remark || item.analysis_reason || '暂无备注' }}
                        </div>
                      </td>
                      <td class="px-5 py-4 align-top">
                        <div class="flex items-center justify-end gap-2">
                          <button
                            @click="viewDetails(item)"
                            class="whitespace-nowrap rounded-2xl border border-slate-200 bg-white px-4 py-2.5 text-xs font-bold text-slate-600 hover:border-indigo-200 hover:text-indigo-600 transition-colors"
                          >
                            查看详情
                          </button>
                          <button
                            v-if="isAdmin"
                            @click="openEdit(item)"
                            class="whitespace-nowrap rounded-2xl bg-rose-50 px-4 py-2.5 text-xs font-bold text-rose-600 hover:bg-rose-100 transition-colors"
                          >
                            调整等级
                          </button>
                        </div>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </template>

            <div v-else class="p-16 text-center">
              <div class="w-20 h-20 rounded-[1.75rem] bg-slate-50 flex items-center justify-center mx-auto mb-4">
                <ShieldAlertIcon class="w-8 h-8 text-slate-200" />
              </div>
              <div class="text-lg font-black text-slate-300 mb-2">当前分类下暂无高风险数据</div>
              <button @click="refreshAll" class="text-indigo-500 font-bold hover:underline">刷新重试</button>
            </div>
          </div>

          <div v-if="total > 0" class="flex items-center justify-center gap-3 pt-2">
            <button
              @click="page > 1 && (page--, fetchItems())"
              :disabled="page === 1"
              class="w-8 h-8 flex items-center justify-center rounded-full text-slate-500 hover:bg-slate-100 hover:text-indigo-600 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronLeftIcon class="w-5 h-5" />
            </button>
            <span class="text-sm font-bold text-slate-500">第 {{ page }} / {{ totalPages }} 页</span>
            <button
              @click="page < totalPages && (page++, fetchItems())"
              :disabled="page >= totalPages"
              class="w-8 h-8 flex items-center justify-center rounded-full text-slate-500 hover:bg-slate-100 hover:text-indigo-600 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronRightIcon class="w-5 h-5" />
            </button>
          </div>
        </div>

        <div v-else class="p-16 text-center">
          <div class="w-24 h-24 rounded-[2rem] bg-slate-50 flex items-center justify-center mx-auto mb-5">
            <ShieldAlertIcon class="w-10 h-10 text-slate-200" />
          </div>
          <div class="text-xl font-black text-slate-300 mb-2">当前没有医疗高风险数据</div>
          <div class="text-sm font-bold text-slate-400 mb-5">等 AI 判断产生高风险结果后，这里会按分类自动展示。</div>
          <button
            @click="refreshAll"
            class="inline-flex items-center gap-2 rounded-2xl bg-indigo-600 px-5 py-3 text-sm font-black text-white shadow-lg shadow-indigo-500/20 hover:bg-indigo-700 transition-colors"
          >
            <RefreshCwIcon class="w-4 h-4" />
            重新加载
          </button>
        </div>
      </div>
    </div>

    <HighRiskDetailModal
      :open="showDetailModal"
      :item="currentItem"
      variant="medical"
      :show-edit="isAdmin"
      @close="showDetailModal = false"
      @edit="handleDetailEdit"
    />

    <div v-if="showEditModal && isAdmin" class="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-sm" @click.self="showEditModal = false">
      <div class="bg-white rounded-[2rem] w-full max-w-sm overflow-hidden shadow-2xl">
        <div class="p-6 text-center">
          <div class="w-16 h-16 bg-rose-50 text-rose-600 rounded-2xl flex items-center justify-center mx-auto mb-4">
            <Edit3Icon class="w-8 h-8" />
          </div>
          <h3 class="text-xl font-black text-slate-800 mb-2">调整风险等级</h3>
          <p class="text-slate-400 text-sm font-bold mb-6">如果调整为中风险或低风险，该记录会从当前医疗高风险页移除。</p>
          <div class="space-y-3">
            <label class="flex items-center gap-3 p-3 rounded-xl border-2 cursor-pointer transition-all hover:bg-rose-50" :class="editForm.risk_level === 'HIGH' ? 'border-rose-500 bg-rose-50' : 'border-slate-100'">
              <input type="radio" v-model="editForm.risk_level" value="HIGH" class="w-5 h-5 text-rose-600 focus:ring-rose-500 border-gray-300">
              <span class="font-bold text-slate-700">🔴 高风险</span>
            </label>
            <label class="flex items-center gap-3 p-3 rounded-xl border-2 cursor-pointer transition-all hover:bg-amber-50" :class="editForm.risk_level === 'MEDIUM' ? 'border-amber-500 bg-amber-50' : 'border-slate-100'">
              <input type="radio" v-model="editForm.risk_level" value="MEDIUM" class="w-5 h-5 text-amber-600 focus:ring-amber-500 border-gray-300">
              <span class="font-bold text-slate-700">🟠 中风险</span>
            </label>
            <label class="flex items-center gap-3 p-3 rounded-xl border-2 cursor-pointer transition-all hover:bg-emerald-50" :class="editForm.risk_level === 'LOW' ? 'border-emerald-500 bg-emerald-50' : 'border-slate-100'">
              <input type="radio" v-model="editForm.risk_level" value="LOW" class="w-5 h-5 text-emerald-600 focus:ring-emerald-500 border-gray-300">
              <span class="font-bold text-slate-700">🟢 低风险</span>
            </label>
          </div>
        </div>
        <div class="p-4 border-t border-slate-100 bg-slate-50/50 flex gap-3">
          <button @click="showEditModal = false" class="flex-1 py-3.5 rounded-xl bg-white border border-slate-200 hover:bg-slate-50 text-slate-600 font-bold transition-all">取消</button>
          <button @click="saveEdit" class="flex-1 py-3.5 rounded-xl bg-rose-500 hover:bg-rose-600 text-white font-bold shadow-lg shadow-rose-500/30 transition-all">保存修改</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import axios from 'axios'
import {
  AlertTriangleIcon,
  BookOpenIcon,
  ChevronDownIcon,
  ChevronLeftIcon,
  ChevronRightIcon,
  ClipboardCheckIcon,
  Edit3Icon,
  FileCheckIcon,
  FlaskConicalIcon,
  Globe2Icon,
  RefreshCwIcon,
  SearchIcon,
  ShieldAlertIcon
} from 'lucide-vue-next'
import { formatSourceLabel } from '../../utils/sourceLabels'
import HighRiskDetailModal from '../../components/HighRiskDetailModal.vue'
import { isAdmin } from '../../utils/auth'

const loadingSummary = ref(false)
const loadingList = ref(false)
const summary = reactive({
  total: 0,
  REGISTRATION: 0,
  APPLICATION: 0,
  RECALL: 0,
  EVENT: 0,
  GUIDANCE: 0,
  CUSTOMS: 0,
  last_updated: null
})
const modules = ref([])
const items = ref([])
const sourceOptions = ref([])
const activeModule = ref('')
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const listLastUpdated = ref(null)
const sortBy = ref('received_desc')
const showDetailModal = ref(false)
const showEditModal = ref(false)
const currentItem = ref({})
const editForm = reactive({
  risk_level: 'HIGH'
})
const filters = reactive({
  keyword: '',
  source: ''
})

const moduleMeta = [
  { key: 'REGISTRATION', label: '注册记录', shortLabel: '注册', icon: FileCheckIcon, valueClass: 'text-emerald-500', iconClass: 'text-emerald-500', hint: '医疗注册高风险数据' },
  { key: 'APPLICATION', label: '申请记录', shortLabel: '申请', icon: FlaskConicalIcon, valueClass: 'text-blue-500', iconClass: 'text-blue-500', hint: '申请类高风险数据' },
  { key: 'RECALL', label: '召回记录', shortLabel: '召回', icon: AlertTriangleIcon, valueClass: 'text-rose-500', iconClass: 'text-rose-500', hint: '召回类高风险数据' },
  { key: 'EVENT', label: '不良事件', shortLabel: '事件', icon: ClipboardCheckIcon, valueClass: 'text-amber-500', iconClass: 'text-amber-500', hint: '事件类高风险数据' },
  { key: 'GUIDANCE', label: '指导文档', shortLabel: '指导', icon: BookOpenIcon, valueClass: 'text-violet-500', iconClass: 'text-violet-500', hint: '指导文档高风险数据' },
  { key: 'CUSTOMS', label: '海关案例', shortLabel: '海关', icon: Globe2Icon, valueClass: 'text-teal-500', iconClass: 'text-teal-500', hint: '海关案例高风险数据' }
]

const summaryCards = computed(() => {
  const totalCard = {
    key: 'TOTAL',
    label: '高风险总数',
    value: summary.total,
    icon: ShieldAlertIcon,
    valueClass: 'text-rose-500',
    iconClass: 'text-rose-500',
    hint: '当前医疗高风险总量'
  }
  return [totalCard, ...moduleMeta.map(module => ({
    key: module.key,
    label: module.label,
    value: summary[module.key] || 0,
    icon: module.icon,
    valueClass: module.valueClass,
    iconClass: module.iconClass,
    hint: module.hint
  }))]
})

const activeModuleLabel = computed(() => {
  return modules.value.find(module => module.key === activeModule.value)?.label || '高风险记录'
})

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize.value)))

const formatDate = (value) => {
  if (!value) return '未知日期'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value).slice(0, 10)
  return date.toLocaleDateString('zh-CN')
}

const formatDateTime = (value) => {
  if (!value) return '暂无'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value)
  return date.toLocaleString('zh-CN', { hour12: false })
}

const fetchSummary = async () => {
  loadingSummary.value = true
  try {
    const [summaryRes, modulesRes, filterRes] = await Promise.all([
      axios.get('/api/medical/high-risk/summary'),
      axios.get('/api/medical/high-risk/modules'),
      axios.get('/api/medical/high-risk/filter-options')
    ])

    Object.assign(summary, summaryRes.data)
    modules.value = modulesRes.data.modules || []
    sourceOptions.value = filterRes.data.sources || []

    if (!activeModule.value) {
      activeModule.value = 'TOTAL'
    } else if (!modules.value.some(module => module.key === activeModule.value) && activeModule.value !== 'TOTAL') {
      activeModule.value = 'TOTAL'
    }
  } finally {
    loadingSummary.value = false
  }
}

const fetchItems = async () => {
  if (!activeModule.value) return
  loadingList.value = true
  try {
    const res = await axios.post('/api/medical/high-risk/list', {
      module: activeModule.value === 'TOTAL' ? null : activeModule.value,
      keyword: filters.keyword || null,
      source: filters.source || null,
      page: page.value,
      page_size: pageSize.value,
      sort_by: sortBy.value
    })

    items.value = res.data.items || []
    total.value = res.data.total || 0
    listLastUpdated.value = res.data.last_updated || null
  } finally {
    loadingList.value = false
  }
}

const refreshAll = async () => {
  await fetchSummary()
  page.value = 1
  await fetchItems()
}

const selectModule = async (moduleKey) => {
  activeModule.value = moduleKey
  page.value = 1
  await fetchItems()
}

const viewDetails = (item) => {
  currentItem.value = item
  showDetailModal.value = true
}

const openEdit = (item) => {
  if (!isAdmin.value) return
  currentItem.value = item
  editForm.risk_level = item.risk_level || 'HIGH'
  showEditModal.value = true
}

const handleDetailEdit = (item) => {
  showDetailModal.value = false
  openEdit(item)
}

const saveEdit = async () => {
  if (!isAdmin.value) return
  if (!currentItem.value?.id) return
  await axios.put(`/api/medical/high-risk/${currentItem.value.id}/risk-level`, {
    risk_level: editForm.risk_level
  })
  showEditModal.value = false
  showDetailModal.value = false
  await refreshAll()
}

onMounted(async () => {
  await refreshAll()
})

const sortOptions = [
  { value: 'received_desc', label: '按接收时间倒序' },
  { value: 'received_asc', label: '按接收时间正序' },
  { value: 'updated_desc', label: '按风险更新时间倒序' },
  { value: 'updated_asc', label: '按风险更新时间正序' },
  { value: 'source_asc', label: '按数据源排序' }
]
</script>
