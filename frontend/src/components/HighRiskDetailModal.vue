<template>
  <Teleport to="body">
    <div
      v-if="open && item"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm"
      @click.self="$emit('close')"
    >
      <div class="bg-white rounded-[2rem] w-full max-w-4xl max-h-[90vh] overflow-hidden shadow-2xl flex flex-col">
        <div class="p-6 pb-4 border-b border-slate-100 flex justify-between items-start">
          <div>
            <div class="text-xl font-black text-slate-800 leading-snug pr-8">{{ detailTitle }}</div>
            <div v-if="detailSubtitle" class="text-sm font-bold text-slate-400 mt-2">{{ detailSubtitle }}</div>
          </div>
          <button
            @click="$emit('close')"
            class="p-2 hover:bg-slate-100 rounded-full transition-colors text-slate-400 hover:text-slate-600"
          >
            <XIcon class="w-6 h-6" />
          </button>
        </div>

        <div class="flex-1 overflow-y-auto p-6 space-y-6">
          <div class="flex flex-wrap items-center gap-3 text-sm">
            <span
              class="px-3 py-1 rounded-lg font-bold border"
              :class="riskBadgeClass"
            >
              {{ riskLabel }}
            </span>
            <span class="px-3 py-1 rounded-lg bg-indigo-50 text-indigo-700 font-bold border border-indigo-100">
              {{ formatSourceLabel(item.source_agency) }}
            </span>
            <span
              v-if="variant === 'medical' && item.module_label"
              class="px-3 py-1 rounded-lg bg-slate-50 text-slate-600 font-bold border border-slate-100"
            >
              {{ item.module_label }}
            </span>
            <span class="text-slate-400 font-mono font-bold">
              {{ dateLabel }}：{{ formatDate(item.received_date || item.publish_date || item.crawled_at) }}
            </span>
            <a
              v-if="variant === 'news' && item.source_url"
              :href="item.source_url"
              target="_blank"
              class="ml-auto flex items-center gap-1 text-indigo-500 hover:text-indigo-700 font-bold text-xs"
            >
              查看原文 <ExternalLinkIcon class="w-3 h-3" />
            </a>
          </div>

          <div
            v-if="variant === 'medical'"
            class="grid grid-cols-1 md:grid-cols-2 gap-4"
          >
            <div class="bg-slate-50 p-4 rounded-2xl border border-slate-100">
              <div class="text-xs font-black uppercase tracking-wide text-slate-400 mb-2">申请人</div>
              <div class="text-sm font-bold text-slate-700">{{ item.applicant || '未知申请人' }}</div>
            </div>
            <div class="bg-slate-50 p-4 rounded-2xl border border-slate-100">
              <div class="text-xs font-black uppercase tracking-wide text-slate-400 mb-2">专有名称 / 标识</div>
              <div class="text-sm font-bold text-slate-700">{{ item.proprietary_name || '暂无' }}</div>
            </div>
          </div>

          <div v-if="item.analysis_reason || hasConfidence" class="bg-rose-50/70 p-4 rounded-2xl border border-rose-100 space-y-3">
            <div class="flex flex-wrap items-center gap-2">
              <div class="text-xs font-black uppercase tracking-wide text-rose-600">AI 判定说明</div>
              <span
                v-if="hasConfidence"
                class="inline-flex items-center px-2.5 py-1 rounded-full text-[11px] font-black bg-white text-indigo-600 border border-indigo-100"
              >
                置信度 {{ confidencePercent }}%
              </span>
              <span
                class="inline-flex items-center px-2.5 py-1 rounded-full text-[11px] font-black bg-white border"
                :class="riskBadgeClass"
              >
                {{ riskLabel }}
              </span>
            </div>
            <div v-if="reasonSections.length" class="rounded-2xl bg-white/80 border border-white overflow-hidden">
              <div
                v-for="(section, index) in reasonSections"
                :key="section.label"
                class="grid grid-cols-[88px_minmax(0,1fr)] gap-3 px-4 py-3"
                :class="{ 'border-t border-slate-100': index > 0 }"
              >
                <div class="text-[12px] font-black text-slate-400 tracking-wide">{{ section.label }}</div>
                <div class="text-sm font-bold text-slate-700 leading-relaxed whitespace-pre-line break-words">
                  {{ section.value }}
                </div>
              </div>
            </div>
            <div v-else class="text-sm font-bold text-slate-600 leading-relaxed whitespace-pre-line">
              <span v-if="item.analysis_reason">{{ item.analysis_reason }}</span>
              <span v-else class="text-slate-400">暂无 AI 判定说明</span>
            </div>
          </div>

          <div>
            <h3 class="text-sm font-black text-slate-400 uppercase tracking-widest mb-2">匹配关键词</h3>
            <div v-if="detailKeywords.length" class="flex flex-wrap gap-2">
              <span
                v-for="keyword in detailKeywords"
                :key="keyword"
                class="px-3 py-1.5 rounded-full text-[12px] font-bold bg-indigo-50 text-indigo-600 border border-indigo-100"
              >
                {{ keyword }}
              </span>
            </div>
            <p v-else class="text-sm font-medium text-slate-400">暂无关键词</p>
          </div>

          <div>
            <h3 class="text-sm font-black text-slate-400 uppercase tracking-widest mb-2">相关产品 / 识别对象</h3>
            <div v-if="detailProducts.length" class="flex flex-wrap gap-2">
              <span
                v-for="product in detailProducts"
                :key="product"
                class="px-3 py-1.5 rounded-full text-[12px] font-bold bg-emerald-50 text-emerald-600 border border-emerald-100"
              >
                {{ product }}
              </span>
            </div>
            <p v-else class="text-sm font-medium text-slate-400">暂无相关产品</p>
          </div>

          <div v-if="detailSummary">
            <h3 class="text-sm font-black text-slate-400 uppercase tracking-widest mb-2">内容摘要</h3>
            <div class="bg-slate-50 p-4 rounded-2xl text-slate-700 font-medium leading-relaxed border border-slate-100">
              {{ detailSummary }}
            </div>
          </div>

          <div v-if="detailContent">
            <h3 class="text-sm font-black text-slate-400 uppercase tracking-widest mb-2">详细内容</h3>
            <div class="text-slate-600 leading-relaxed font-medium whitespace-pre-line">
              {{ detailContent }}
            </div>
          </div>
        </div>

        <div class="p-4 border-t border-slate-100 bg-slate-50/50 flex justify-end gap-3">
          <button
            v-if="showEdit"
            @click="$emit('edit', item)"
            class="px-4 py-2 rounded-xl bg-white border border-slate-200 hover:border-rose-300 text-rose-600 font-bold text-sm shadow-sm transition-colors"
          >
            {{ editLabel }}
          </button>
          <button
            @click="$emit('close')"
            class="px-6 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-sm shadow-lg shadow-indigo-500/20 transition-colors"
          >
            关闭
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { computed } from 'vue'
import { ExternalLinkIcon, XIcon } from 'lucide-vue-next'
import { formatSourceLabel } from '../utils/sourceLabels'

const props = defineProps({
  open: { type: Boolean, default: false },
  item: { type: Object, default: () => ({}) },
  variant: { type: String, default: 'news' },
  showEdit: { type: Boolean, default: true },
  editLabel: { type: String, default: '调整等级' },
})

defineEmits(['close', 'edit'])

const stripHtml = (value) =>
  String(value || '')
    .replace(/<[^>]+>/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()

const normalizeText = (value) => stripHtml(value).replace(/\s+/g, ' ').trim()

const detailTitle = computed(() => props.item?.device_name || props.item?.title || '无标题记录')
const detailSubtitle = computed(() => {
  if (props.variant === 'medical') return props.item?.applicant || '未知申请人'
  return ''
})

const dedupeTextBlocks = (...values) => {
  const seen = new Set()
  return values
    .map((value) => normalizeText(value))
    .filter(Boolean)
    .filter((value) => {
      if (seen.has(value)) return false
      seen.add(value)
      return true
    })
}

const summaryBlocks = computed(() => {
  const item = props.item || {}
  return dedupeTextBlocks(item.description, item.summary, item.remark)
})

const detailSummary = computed(() => {
  const summaryText = summaryBlocks.value.join('\n\n')
  const contentText = normalizeText(props.item?.content)
  return summaryText || contentText || '暂无摘要'
})

const detailContent = computed(() => {
  const contentText = normalizeText(props.item?.content)
  if (!contentText) return ''
  if (!summaryBlocks.value.length) return ''
  if (summaryBlocks.value.includes(contentText)) return ''
  if (contentText === detailSummary.value) return ''
  return contentText
})

const detailKeywords = computed(() =>
  String(props.item?.keywords || '')
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
)

const detailProducts = computed(() =>
  String(props.item?.affected_products || '')
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
)

const reasonSections = computed(() => {
  const reason = String(props.item?.analysis_reason || '').trim()
  if (!reason) return []

  const match = reason.match(/类型：(.+?)(?:\s*\|\s*判定类别：(.+?))?(?:\s*\|\s*依据：(.+))?$/)
  if (!match) return []

  const sections = []
  const dataType = String(match[1] || '').trim()
  const category = String(match[2] || '').trim()
  const basis = String(match[3] || '').trim()

  if (dataType) sections.push({ label: '类型', value: dataType })
  if (category) sections.push({ label: '判定类别', value: category })
  if (basis) sections.push({ label: '依据', value: basis })
  return sections
})

const hasConfidence = computed(() => {
  const value = Number(props.item?.confidence)
  return !Number.isNaN(value)
})

const confidencePercent = computed(() => Math.round((Number(props.item?.confidence || 0) || 0) * 100))

const riskLabel = computed(() => {
  const risk = String(props.item?.risk_level || 'LOW').toUpperCase()
  if (risk === 'HIGH') return '高风险'
  if (risk === 'MEDIUM') return '中风险'
  return '低风险'
})

const riskBadgeClass = computed(() => {
  const risk = String(props.item?.risk_level || 'LOW').toUpperCase()
  if (risk === 'HIGH') return 'bg-rose-50 text-rose-600 border-rose-100'
  if (risk === 'MEDIUM') return 'bg-amber-50 text-amber-600 border-amber-100'
  return 'bg-emerald-50 text-emerald-600 border-emerald-100'
})

const dateLabel = computed(() => (props.variant === 'medical' ? '接收日期' : '发布时间'))

const formatDate = (value) => {
  if (!value) return '未知日期'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value).slice(0, 10)
  return date.toLocaleDateString('zh-CN')
}
</script>
