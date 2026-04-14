<template>
  <div class="w-full mx-auto transition-all duration-300 ease-in-out font-sans text-slate-800">
    <div class="grid grid-cols-1 md:grid-cols-3 xl:grid-cols-4 gap-6 mb-8">
      <div class="bg-rose-500 text-white rounded-[2rem] p-7 shadow-xl shadow-rose-200/50 relative overflow-hidden">
        <div class="absolute -right-6 -bottom-8 opacity-10">
          <AlertTriangleIcon class="w-28 h-28" />
        </div>
        <div class="relative z-10">
          <div class="text-xs font-black uppercase tracking-[0.2em] text-white/80 mb-3">高风险总数</div>
          <div class="text-5xl font-black tracking-tight">{{ stats.total }}</div>
          <div class="text-sm font-bold text-white/80 mt-2">当前仍处于高风险等级</div>
        </div>
      </div>

      <div class="bg-white rounded-[2rem] p-7 border border-slate-100 shadow-sm">
        <div class="flex items-center justify-between mb-4">
          <div class="text-xs font-black uppercase tracking-[0.2em] text-slate-400">今日新增</div>
          <ClockIcon class="w-5 h-5 text-indigo-400" />
        </div>
        <div class="text-4xl font-black tracking-tight text-slate-800">{{ stats.today_new }}</div>
        <div class="text-sm font-bold text-slate-400 mt-2">按发布日期或抓取时间统计</div>
      </div>

      <div class="bg-white rounded-[2rem] p-7 border border-slate-100 shadow-sm">
        <div class="flex items-center justify-between mb-4">
          <div class="text-xs font-black uppercase tracking-[0.2em] text-slate-400">涉及来源</div>
          <DatabaseIcon class="w-5 h-5 text-indigo-400" />
        </div>
        <div class="text-4xl font-black tracking-tight text-slate-800">{{ stats.source_count }}</div>
        <div class="text-sm font-bold text-slate-400 mt-2">当前高风险覆盖的数据来源</div>
      </div>

      <div class="bg-white rounded-[2rem] p-7 border border-slate-100 shadow-sm">
        <div class="flex items-center justify-between mb-4">
          <div class="text-xs font-black uppercase tracking-[0.2em] text-slate-400">最近更新</div>
          <RefreshCwIcon class="w-5 h-5 text-indigo-400" />
        </div>
        <div class="text-lg font-black tracking-tight text-slate-800 leading-snug">{{ formatDateTime(stats.last_updated) }}</div>
        <div class="text-sm font-bold text-slate-400 mt-2">高风险预警数据更新时间</div>
      </div>
    </div>

    <div class="sticky top-6 z-40 mb-8 select-none">
      <div class="backdrop-blur-xl bg-white/95 border border-slate-200/60 p-4 rounded-[2.5rem] shadow-2xl shadow-slate-200/40 flex flex-col gap-4 transition-all duration-300 hover:shadow-rose-100/40">
        <div class="flex flex-col md:flex-row items-center gap-3">
          <div class="flex-1 w-full relative group">
            <SearchIcon class="absolute w-5 h-5 left-5 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-rose-500 transition-colors duration-300" />
            <input
              v-model="filters.keyword"
              @keyup.enter="page = 1; search()"
              type="text"
              placeholder="输入关键词，搜索标题或内容..."
              class="w-full pl-14 pr-6 py-3.5 bg-slate-50 border border-transparent rounded-2xl text-slate-700 font-bold placeholder-slate-400 focus:bg-white focus:border-rose-200 focus:ring-4 focus:ring-rose-50 transition-all outline-none"
            />
          </div>

          <div class="flex items-center gap-2 shrink-0">
            <button @click="search" class="p-3.5 bg-slate-100 hover:bg-slate-200 text-slate-600 rounded-2xl transition-all active:scale-95 group" title="立即查询">
              <SearchIcon class="w-5 h-5 group-hover:scale-110 transition-transform" />
            </button>
            <button @click="refresh" class="p-3.5 bg-slate-100 hover:bg-slate-200 text-slate-600 rounded-2xl transition-all active:scale-95 group" title="刷新列表">
              <RefreshCwIcon class="w-5 h-5 group-hover:rotate-180 transition-transform duration-500" :class="{ 'animate-spin': loading }" />
            </button>
            <button @click="resetFilters" class="p-3.5 bg-slate-100 hover:bg-slate-200 text-slate-600 rounded-2xl transition-all active:scale-95 group" title="重置筛选">
              <RotateCcwIcon class="w-5 h-5 group-hover:-rotate-90 transition-transform duration-500" />
            </button>
          </div>
        </div>

        <div class="flex flex-wrap items-center gap-3 border-t border-slate-100 pt-3">
          <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-3 flex-1 min-w-[320px]">
            <div class="relative group">
              <select v-model="filters.source" @change="page = 1; search()" class="w-full appearance-none bg-slate-50 hover:bg-rose-50/50 border border-transparent hover:border-rose-100 rounded-xl px-5 py-3 text-sm font-bold text-slate-600 focus:ring-4 focus:ring-rose-50 transition-all outline-none cursor-pointer">
                <option value="">🛰️ 所有数据源</option>
                <option v-for="source in sourceOptions" :key="source" :value="source">{{ formatSourceLabel(source) }}</option>
              </select>
              <ChevronDownIcon class="absolute right-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 pointer-events-none group-hover:text-rose-400" />
            </div>

            <div class="relative group">
              <select v-model="filters.matched_keywords" @change="page = 1; search()" class="w-full appearance-none bg-slate-50 hover:bg-rose-50/50 border border-transparent hover:border-rose-100 rounded-xl px-4 py-3 text-sm font-bold text-slate-600 focus:ring-4 focus:ring-rose-50 transition-all outline-none cursor-pointer truncate pr-10">
                <option value="">🏷️ 所有匹配关键词</option>
                <option v-for="kw in matchedKeywordOptions" :key="kw" :value="kw">{{ kw }}</option>
              </select>
              <ChevronDownIcon class="absolute right-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 pointer-events-none group-hover:text-rose-400" />
            </div>

            <div class="hidden xl:block"></div>
          </div>

          <div class="flex items-center gap-2 bg-slate-50 border border-slate-100 rounded-xl px-1 py-1 min-w-[320px] transition-all focus-within:ring-4 focus-within:ring-rose-50 focus-within:border-rose-100 group">
            <input v-model="filters.start_date" @change="page = 1; search()" type="date" class="bg-transparent border-none rounded-lg px-3 py-2 text-xs font-bold text-slate-600 hover:text-rose-600 transition-colors focus:ring-0 outline-none w-full" />
            <span class="text-slate-300 font-bold text-xs shrink-0">至</span>
            <input v-model="filters.end_date" @change="page = 1; search()" type="date" class="bg-transparent border-none rounded-lg px-3 py-2 text-xs font-bold text-slate-600 hover:text-rose-600 transition-colors focus:ring-0 outline-none w-full" />
            <div class="h-4 w-px bg-slate-200 mx-1 hidden sm:block"></div>
            <div class="px-3 shrink-0">
              <ClockIcon class="w-4 h-4 text-slate-300 group-hover:text-rose-400 transition-colors" />
            </div>
          </div>
        </div>

        <div v-if="activeFilterChips.length" class="flex flex-wrap items-center gap-2">
          <span class="text-xs font-black uppercase tracking-[0.18em] text-slate-300">当前筛选</span>
          <button
            v-for="chip in activeFilterChips"
            :key="chip.key"
            @click="clearFilterChip(chip.key)"
            class="inline-flex items-center gap-2 rounded-full border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-black text-rose-700 hover:bg-rose-100 transition-colors"
          >
            <span>{{ chip.label }}</span>
            <XIcon class="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>

    <div class="mb-4 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3">
      <div class="flex flex-wrap items-center gap-3 text-sm text-slate-500 font-bold">
        <span>搜索结果 {{ filteredTotal }} 条记录</span>
        <span class="text-slate-300">|</span>
        <span>数据更新时间：{{ formatDateTime(lastUpdated) }}</span>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <select v-model="sortBy" @change="page = 1; search()" class="appearance-none bg-white border border-slate-200 hover:border-rose-200 rounded-2xl px-5 py-3 text-sm font-bold text-slate-600 focus:ring-2 focus:ring-rose-100 outline-none min-w-[190px]">
          <option v-for="option in sortOptions" :key="option.value" :value="option.value">{{ option.label }}</option>
        </select>
        <select v-model.number="pageSize" @change="page = 1; search()" class="appearance-none bg-white border border-slate-200 hover:border-rose-200 rounded-2xl px-5 py-3 text-sm font-bold text-slate-600 focus:ring-2 focus:ring-rose-100 outline-none min-w-[120px]">
          <option :value="10">10 / 页</option>
          <option :value="20">20 / 页</option>
          <option :value="50">50 / 页</option>
          <option :value="100">100 / 页</option>
        </select>
      </div>
    </div>

    <div class="flex flex-col gap-4 min-h-[520px] relative">
      <div v-if="loading" class="absolute inset-0 z-20 rounded-[2rem] bg-white/70 backdrop-blur-sm flex items-center justify-center">
        <div class="flex flex-col items-center">
          <RefreshCwIcon class="w-10 h-10 text-rose-500 animate-spin mb-4" />
          <span class="text-sm font-bold text-slate-500">正在加载高风险预警数据...</span>
        </div>
      </div>

      <div
        v-for="item in items"
        :key="item.id"
        class="group bg-white rounded-[2rem] p-6 shadow-sm border border-rose-100/70 hover:shadow-xl hover:shadow-rose-100/50 transition-all duration-300"
      >
        <div class="flex items-start gap-4">
          <div class="shrink-0 pt-1">
            <div class="w-12 h-12 rounded-2xl bg-rose-50 border border-rose-100 flex items-center justify-center text-rose-600">
              <AlertTriangleIcon class="w-5 h-5" />
            </div>
          </div>

          <div class="flex-1 min-w-0">
            <div class="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-3 mb-3">
              <div class="min-w-0">
                <div class="flex flex-wrap items-center gap-2 mb-2">
                  <span class="inline-flex rounded-full bg-rose-100 px-3 py-1 text-xs font-black text-rose-600 border border-rose-200">高风险</span>
                  <span class="inline-flex rounded-full bg-indigo-50 px-3 py-1 text-xs font-black text-indigo-600 border border-indigo-100">{{ formatSourceLabel(item.source_agency) }}</span>
                  <span class="text-xs font-bold text-slate-400">{{ formatDate(item.publish_date || item.crawled_at) }}</span>
                </div>
                <h3 class="text-lg font-black leading-snug text-slate-800">{{ item.title }}</h3>
              </div>
              <div class="flex items-center gap-2 shrink-0">
                <button @click="viewDetails(item)" class="rounded-2xl border border-slate-200 bg-white px-4 py-2.5 text-xs font-bold text-slate-600 hover:border-indigo-200 hover:text-indigo-600 transition-colors">查看详情</button>
                <button v-if="isAdmin" @click="openEdit(item)" class="rounded-2xl bg-rose-50 px-4 py-2.5 text-xs font-bold text-rose-600 hover:bg-rose-100 transition-colors">调整等级</button>
                <a v-if="item.source_url" :href="item.source_url" target="_blank" class="rounded-2xl bg-slate-900 px-4 py-2.5 text-xs font-bold text-white hover:bg-slate-800 transition-colors inline-flex items-center gap-1.5">
                  <span>原文</span>
                  <ExternalLinkIcon class="w-3.5 h-3.5" />
                </a>
              </div>
            </div>

            <p class="text-sm text-slate-500 leading-relaxed mb-4 line-clamp-2">
              <span v-if="item.summary || item.content">{{ stripHtml(item.summary || item.content) }}</span>
              <span v-else class="text-slate-300 italic">暂无详细摘要内容...</span>
            </p>

            <div class="flex flex-wrap items-center gap-2 pt-4 border-t border-slate-100">
              <template v-if="item.keywords">
                <span v-for="kw in item.keywords.split(',').slice(0, 3)" :key="kw" class="px-3 py-1 rounded-full bg-violet-50 border border-violet-100 text-violet-700 text-xs font-bold">
                  匹配: {{ kw.trim() }}
                </span>
              </template>
              <template v-if="item.affected_products">
                <span v-for="prod in item.affected_products.split(',').slice(0, 2)" :key="prod" class="px-3 py-1 rounded-full bg-amber-50 border border-amber-100 text-amber-700 text-xs font-bold">
                  {{ prod.trim() }}
                </span>
              </template>
              <span v-if="item.analysis_reason" class="px-3 py-1 rounded-full bg-slate-50 border border-slate-200 text-slate-500 text-xs font-bold max-w-full truncate" :title="item.analysis_reason">
                判定理由: {{ item.analysis_reason }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <div v-if="items.length === 0 && !loading" class="bg-white rounded-[2.5rem] p-20 text-center border border-slate-100 shadow-sm flex flex-col items-center">
        <div class="w-24 h-24 bg-rose-50 rounded-[2rem] flex items-center justify-center mb-6 shadow-inner">
          <AlertTriangleIcon class="w-10 h-10 text-rose-200" />
        </div>
        <div class="text-xl font-black text-slate-300 mb-2">暂无高风险预警数据</div>
        <button @click="refresh" class="text-rose-500 font-bold hover:underline">刷新重试</button>
      </div>
    </div>

    <div v-if="filteredTotal > 0" class="mt-8 flex items-center justify-center gap-3 select-none px-4 py-2 sticky bottom-6 z-40 bg-white/90 backdrop-blur-xl border border-white/40 shadow-2xl rounded-full w-fit mx-auto transition-all duration-300">
      <button
        @click="page > 1 && (page--, search())"
        :disabled="page === 1"
        class="w-8 h-8 flex items-center justify-center rounded-full text-slate-500 hover:bg-slate-100 hover:text-rose-600 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
      >
        <ChevronLeftIcon class="w-5 h-5" />
      </button>
      <span class="text-sm font-bold text-slate-500">第 {{ page }} / {{ totalPages }} 页</span>
      <button
        @click="page < totalPages && (page++, search())"
        :disabled="page >= totalPages"
        class="w-8 h-8 flex items-center justify-center rounded-full text-slate-500 hover:bg-slate-100 hover:text-rose-600 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
      >
        <ChevronRightIcon class="w-5 h-5" />
      </button>
    </div>

    <HighRiskDetailModal
      :open="showDetailModal"
      :item="currentItem"
      variant="news"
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
          <p class="text-slate-400 text-sm font-bold mb-6">如果调整为中风险或低风险，该记录会从当前高风险页移除。</p>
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
import { ref, onMounted, reactive, computed } from 'vue'
import axios from 'axios'
import { SearchIcon, ChevronLeftIcon, ChevronRightIcon, RefreshCwIcon, RotateCcwIcon, AlertTriangleIcon, DatabaseIcon, ClockIcon, ChevronDownIcon, Edit3Icon } from 'lucide-vue-next'
import HighRiskDetailModal from '../components/HighRiskDetailModal.vue'
import { formatSourceLabel } from '../utils/sourceLabels'
import { isAdmin } from '../utils/auth'

const items = ref([])
const loading = ref(false)
const page = ref(1)
const pageSize = ref(10)
const sortBy = ref('publish_desc')
const filteredTotal = ref(0)
const lastUpdated = ref('')
const sourceOptions = ref([])
const matchedKeywordOptions = ref([])
const showDetailModal = ref(false)
const showEditModal = ref(false)
const currentItem = ref({})
const editForm = reactive({ risk_level: 'HIGH' })
const filters = reactive({
  keyword: '',
  source: '',
  matched_keywords: '',
  start_date: '',
  end_date: ''
})
const stats = reactive({
  total: 0,
  today_new: 0,
  source_count: 0,
  last_updated: ''
})

const sortOptions = [
  { value: 'publish_desc', label: '按发布时间排序' },
  { value: 'publish_asc', label: '发布时间最早' },
  { value: 'updated_desc', label: '按抓取时间排序' },
  { value: 'updated_asc', label: '抓取时间最早' },
  { value: 'source_asc', label: '按来源排序' }
]

const totalPages = computed(() => Math.ceil(filteredTotal.value / pageSize.value) || 1)
const activeFilterChips = computed(() => {
  const chips = []

  if (filters.keyword) chips.push({ key: 'keyword', label: `关键词：${filters.keyword}` })
  if (filters.source) chips.push({ key: 'source', label: `来源：${formatSourceLabel(filters.source)}` })
  if (filters.matched_keywords) chips.push({ key: 'matched_keywords', label: `匹配词：${filters.matched_keywords}` })
  if (filters.start_date) chips.push({ key: 'start_date', label: `开始：${filters.start_date}` })
  if (filters.end_date) chips.push({ key: 'end_date', label: `结束：${filters.end_date}` })

  return chips
})

const formatDate = (d) => d ? new Date(d).toLocaleDateString('zh-CN') : '-'
const formatDateTime = (d) => d ? new Date(d).toLocaleString('zh-CN') : '暂无'
const stripHtml = (html) => {
  if (!html) return ''
  const tmp = document.createElement('DIV')
  tmp.innerHTML = html
  return tmp.textContent || tmp.innerText || ''
}

const fetchStats = async () => {
  const res = await axios.get('/api/high-risk/stats')
  Object.assign(stats, res.data)
}

const fetchFilterOptions = async () => {
  const res = await axios.get('/api/high-risk/filter-options')
  sourceOptions.value = res.data.sources || []
  matchedKeywordOptions.value = res.data.matched_keywords || []
  lastUpdated.value = res.data.last_updated || ''
}

const search = async () => {
  loading.value = true
  try {
    const listRes = await axios.post('/api/high-risk/search', {
      keyword: filters.keyword || null,
      source: filters.source || null,
      matched_keywords: filters.matched_keywords || null,
      start_date: filters.start_date || null,
      end_date: filters.end_date || null,
      sort_by: sortBy.value,
      page: page.value,
      page_size: pageSize.value
    })
    items.value = listRes.data.items || []
    filteredTotal.value = listRes.data.total || 0
    lastUpdated.value = listRes.data.last_updated || lastUpdated.value
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

const refresh = async () => {
  await Promise.all([fetchStats(), fetchFilterOptions()])
  await search()
}

const resetFilters = async () => {
  filters.keyword = ''
  filters.source = ''
  filters.matched_keywords = ''
  filters.start_date = ''
  filters.end_date = ''
  sortBy.value = 'publish_desc'
  pageSize.value = 10
  page.value = 1
  await refresh()
}

const clearFilterChip = async (key) => {
  if (!(key in filters)) return
  filters[key] = ''
  page.value = 1
  await search()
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
  if (!currentItem.value.id) return
  try {
    await axios.put(`/api/high-risk/${currentItem.value.id}/risk-level`, {
      risk_level: editForm.risk_level
    })
    showEditModal.value = false
    if (editForm.risk_level !== 'HIGH') {
      items.value = items.value.filter(i => i.id !== currentItem.value.id)
      filteredTotal.value = Math.max(0, filteredTotal.value - 1)
    } else {
      const idx = items.value.findIndex(i => i.id === currentItem.value.id)
      if (idx !== -1) items.value[idx].risk_level = 'HIGH'
    }
    await Promise.all([fetchStats(), fetchFilterOptions()])
  } catch (e) {
    console.error(e)
    alert('保存失败: ' + e.message)
  }
}

onMounted(refresh)
</script>
