<template>
  <div>
    <!-- Stats Cards Row (Moved up since banner removed) -->
    <div class="grid grid-cols-12 gap-6 mb-8 mt-4">
       <!-- Card 1: Total News -->
       <div class="col-span-full sm:col-span-6 xl:col-span-3 bg-white shadow-[0_2px_10px_-3px_rgba(6,81,237,0.1)] rounded-2xl p-6 relative overflow-hidden group hover:shadow-lg transition-all duration-300 border border-slate-100">
           <div class="absolute -right-6 -bottom-6 opacity-[0.05] group-hover:opacity-[0.1] transition-opacity duration-500">
               <NewspaperIcon class="w-32 h-32 text-blue-600" />
           </div>
           
           <header class="flex justify-between items-center mb-6 relative z-10">
               <div class="bg-blue-50/80 p-2 rounded-lg border border-blue-100 backdrop-blur-sm">
                   <NewspaperIcon class="w-5 h-5 text-blue-600" />
               </div>
               <span class="text-xs font-bold text-slate-400 uppercase tracking-widest">新闻总数</span>
           </header>
           
           <div class="relative z-10">
               <div class="text-4xl font-black text-slate-800 tracking-tight mb-2">{{ animatedTotal }}</div>
               <div class="flex items-center gap-2">
                   <span class="text-xs font-medium text-emerald-600 bg-emerald-50 px-1.5 py-0.5 rounded-full border border-emerald-100 border-opacity-50">全域监控中</span>
               </div>
           </div>
       </div>

       <!-- Card 2: High Risk -->
       <div class="col-span-full sm:col-span-6 xl:col-span-3 bg-white shadow-[0_2px_10px_-3px_rgba(225,29,72,0.1)] rounded-2xl p-6 relative overflow-hidden group hover:shadow-lg transition-all duration-300 border border-rose-50/50">
           <div class="absolute inset-0 bg-gradient-to-br from-white via-white to-rose-50/30 opacity-0 group-hover:opacity-100 transition-opacity duration-500"></div>
           <div class="absolute -right-6 -bottom-6 opacity-[0.05] group-hover:opacity-[0.1] transition-opacity duration-500">
               <AlertTriangleIcon class="w-32 h-32 text-rose-600" />
           </div>
           
           <header class="flex justify-between items-center mb-6 relative z-10">
                <div class="bg-rose-50/80 p-2 rounded-lg border border-rose-100 backdrop-blur-sm">
                   <AlertTriangleIcon class="w-5 h-5 text-rose-600" />
               </div>
               <span class="text-xs font-bold text-slate-400 uppercase tracking-widest">高风险预警</span>
           </header>
           
           <div class="relative z-10">
               <div class="text-4xl font-black text-slate-800 tracking-tight mb-2">{{ animatedHigh }}</div>
               <div class="flex items-center gap-2">
                   <span class="flex items-center text-xs font-bold text-rose-500 bg-rose-50 px-2 py-0.5 rounded-full border border-rose-100">
                       +{{ rawStats.high_today || 0 }} 新增
                   </span>
                   <span class="text-[10px] text-slate-400">今日</span>
               </div>
           </div>
       </div>

       <!-- Card 3: Active Spiders -->
       <div class="col-span-full sm:col-span-6 xl:col-span-3 bg-white shadow-[0_2px_10px_-3px_rgba(16,185,129,0.1)] rounded-2xl p-6 relative overflow-hidden group hover:shadow-lg transition-all duration-300 border border-slate-100">
           <div class="absolute -right-6 -bottom-6 opacity-[0.05] group-hover:opacity-[0.1] transition-opacity duration-500">
               <ActivityIcon class="w-32 h-32 text-emerald-600" />
           </div>
           
           <header class="flex justify-between items-center mb-6 relative z-10">
               <div class="bg-emerald-50/80 p-2 rounded-lg border border-emerald-100 backdrop-blur-sm">
                   <ActivityIcon class="w-5 h-5 text-emerald-600" />
               </div>
               <span class="text-xs font-bold text-slate-400 uppercase tracking-widest">活跃节点</span>
           </header>
           
           <div class="relative z-10">
               <div class="text-4xl font-black text-slate-800 tracking-tight mb-2">{{ animatedSpiders }}</div>
               <div class="flex items-center gap-2">
                   <div class="flex h-2 w-2 relative">
                        <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                        <span class="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
                   </div>
                   <span class="text-xs font-medium text-emerald-600">系统运行正常</span>
               </div>
           </div>
       </div>

       <!-- Card 4: Pending AI -->
       <div class="col-span-full sm:col-span-6 xl:col-span-3 bg-white shadow-[0_2px_10px_-3px_rgba(99,102,241,0.1)] rounded-2xl p-6 relative overflow-hidden group hover:shadow-lg transition-all duration-300 border border-slate-100">
           <div class="absolute -right-6 -bottom-6 opacity-[0.05] group-hover:opacity-[0.1] transition-opacity duration-500">
               <BotIcon class="w-32 h-32 text-indigo-600" />
           </div>
           
           <header class="flex justify-between items-center mb-6 relative z-10">
               <div class="bg-indigo-50/80 p-2 rounded-lg border border-indigo-100 backdrop-blur-sm">
                   <BotIcon class="w-5 h-5 text-indigo-600" />
               </div>
               <span class="text-xs font-bold text-slate-400 uppercase tracking-widest">待 AI 分析</span>
           </header>
           
           <div class="relative z-10">
               <div class="text-4xl font-black text-slate-800 tracking-tight mb-2">{{ animatedPending }}</div>
               <div class="flex items-center gap-2">
                   <span class="text-xs font-medium text-slate-400">当前任务队列</span>
               </div>
           </div>
       </div>
    </div>

    <!-- Tier 2: Visual Analytics (Charts) -->
    <div class="grid grid-cols-12 gap-6 mb-8">
        <!-- Main Trend Chart -->
        <div class="col-span-full sm:col-span-8 bg-white shadow-[0_2px_15px_-3px_rgba(0,0,0,0.07)] rounded-2xl p-6 border border-slate-100 flex flex-col">
            <header class="flex justify-between items-center mb-6">
                <div>
                   <h2 class="text-lg font-bold text-slate-800">风险趋势</h2>
                   <p class="text-xs text-slate-400 mt-1">最近 7 天各机构高风险数据监测趋势</p>
                </div>
            </header>
            <div class="flex-1 min-h-[350px]">
                 <!-- ECharts container -->
                 <div ref="trendChartRef" class="w-full h-full min-h-[350px]"></div>
            </div>
        </div>

        <!-- Risk Distribution (Donut) -->
        <div class="col-span-full sm:col-span-4 bg-white shadow-[0_2px_15px_-3px_rgba(0,0,0,0.07)] rounded-2xl p-6 border border-slate-100 flex flex-col">
             <header class="flex justify-between items-center mb-6">
                <div>
                   <h2 class="text-lg font-bold text-slate-800">风险来源分布</h2>
                   <p class="text-xs text-slate-400 mt-1">当前高风险数据来源占比</p>
                </div>
            </header>
            <div class="flex-1 min-h-[350px] flex items-center justify-center relative">
                 <!-- ECharts container -->
                 <div ref="distChartRef" class="w-full h-full min-h-[350px]"></div>
            </div>
        </div>
    </div>

    <!-- Tier 3: High Priority Intelligence (Horizontal Grid) -->
    <div class="col-span-full bg-white shadow-[0_2px_15px_-3px_rgba(0,0,0,0.07)] rounded-2xl p-6 border border-slate-100">
        <header class="mb-6 flex justify-between items-center">
            <h2 class="text-lg font-bold text-slate-800 flex items-center gap-2">
                <span class="relative flex h-3 w-3">
                  <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-rose-400 opacity-75"></span>
                  <span class="relative inline-flex rounded-full h-3 w-3 bg-rose-500"></span>
                </span>
                实时风险情报
            </h2>
            <router-link to="/high-risk" class="text-xs text-slate-400 hover:text-indigo-600 font-medium flex items-center gap-1 transition-colors">
                查看全部 <ArrowRightIcon class="w-3 h-3" />
            </router-link>
        </header>
        
        <div v-if="latestRisks.length === 0" class="h-40 flex items-center justify-center flex-col gap-3 text-slate-400">
                <div class="bg-slate-50 p-4 rounded-full">
                <InboxIcon class="w-8 h-8 text-slate-300" />
                </div>
                <span class="text-sm">暂无高风险情报</span>
        </div>
        
        <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                <div v-for="item in latestRisks.slice(0, 4)" :key="item.id" class="flex flex-col bg-white p-5 rounded-xl border border-slate-100 shadow-sm hover:shadow-[0_8px_30px_rgb(0,0,0,0.04)] hover:-translate-y-1 transition-all duration-300 group relative overflow-hidden">
                    <!-- Gradient Top Border -->
                    <div class="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-rose-400 to-rose-500"></div>
                    
                    <!-- Header -->
                    <div class="flex justify-between items-start mb-3">
                        <span class="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold bg-rose-50 text-rose-600 border border-rose-100">
                            HIGH
                        </span>
                        <span class="text-[10px] font-mono text-slate-400 bg-slate-50 px-1.5 py-0.5 rounded">
                            {{ formatDate(item.publish_date) }}
                        </span>
                    </div>

                    <!-- Title -->
                    <h3 class="text-sm font-bold text-slate-800 leading-relaxed line-clamp-2 mb-4 group-hover:text-indigo-600 transition-colors flex-1" :title="item.title">
                        {{ item.title }}
                    </h3>

                    <!-- Footer -->
                    <div class="flex items-center justify-between pt-4 border-t border-slate-50 mt-auto">
                        <span class="text-xs font-semibold text-slate-500 flex items-center gap-1">
                            <span class="w-1.5 h-1.5 rounded-full bg-slate-300"></span>
                            {{ item.source_agency || 'Unknown' }}
                        </span>
                        <button class="text-xs font-semibold text-indigo-500 hover:text-indigo-600 bg-indigo-50 hover:bg-indigo-100 px-2.5 py-1.5 rounded-lg transition-colors">
                            详情
                        </button>
                    </div>
                </div>
        </div>
    </div>

  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted, nextTick, watch, shallowRef } from 'vue'
import axios from 'axios'
import { createReconnectableWebSocket } from '../utils/websocket'
import * as echarts from 'echarts'
import { NewspaperIcon, AlertTriangleIcon, ActivityIcon, BotIcon, ArrowRightIcon, InboxIcon } from 'lucide-vue-next'

// --- Animation Helper ---
function useAnimatedNumber(targetValue) {
  const current = ref(0)
  
  watch(targetValue, (newVal) => {
    // Simple tween
    const start = current.value
    const end = Number(newVal) || 0
    const duration = 1000 // ms
    const startTime = performance.now()

    const animate = (time) => {
      const elapsed = time - startTime
      const progress = Math.min(elapsed / duration, 1)
      // Ease out quart
      const ease = 1 - Math.pow(1 - progress, 4)
      
      current.value = Math.floor(start + (end - start) * ease)

      if (progress < 1) {
        requestAnimationFrame(animate)
      } else {
        current.value = end
      }
    }
    requestAnimationFrame(animate)
  }, { immediate: true })

  return current
}

// Stats Data
const rawStats = ref({ total: 0, high: 0, medium: 0, low: 0, pending: 0 })
// Animated Stats
const animatedTotal = useAnimatedNumber(() => rawStats.value.total)
const animatedHigh = useAnimatedNumber(() => rawStats.value.high)

// Add specific animated numbers for other cards if we had real data for them
const activeSpiders = ref(3) // Mock for now, could be dynamic
const animatedSpiders = useAnimatedNumber(activeSpiders)
const animatedPending = useAnimatedNumber(() => rawStats.value.pending)

const trendChartRef = ref(null)
const distChartRef = ref(null) 
// Use shallowRef for ECharts instances to avoid reactivity overhead
const trendChartInstance = shallowRef(null)
const distChartInstance = shallowRef(null)
let pollingTimer = null

// Latest Risks
const latestRisks = ref([])

const fetchStats = async () => {
    try {
        const [statsRes, risksRes, trendsRes] = await Promise.all([
            axios.get('/api/dashboard/stats'),
            axios.get('/api/dashboard/risks'),
            axios.get('/api/dashboard/trends')
        ])
        // Update raw stats
        rawStats.value = statsRes.data
        
        // Update Latest Risks
        latestRisks.value = risksRes.data
        
        // Update Trend Chart
        initTrendChart(trendsRes.data)

        // Update Dist Chart (Donut)
        initDistChart(statsRes.data.distribution || [])
        
    } catch (e) {
        console.error("Polling error:", e)
        // Ensure charts allow resize even if fetch fails initially
    }
}

const formatDate = (dateString) => {
    if (!dateString) return ''
    const date = new Date(dateString)
    return date.toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit' })
}

// --- Chart Init ---

const initDistChart = (data = []) => {
    if (!distChartRef.value) return
    
    // Initialize if not exists
    let myChart = distChartInstance.value
    if (!myChart) {
        myChart = echarts.init(distChartRef.value)
        distChartInstance.value = myChart
        
        // Resize observer handling is already set up in onMounted
    }

    // Clean data for ECharts {name: 'Label', value: 10}
    const chartData = data.map(d => ({ name: d.label, value: d.value }))
    
    // Total for center
    const total = chartData.reduce((acc, cur) => acc + cur.value, 0)

    const option = {
        color: ['#ff5252', '#fb8c00', '#2bb1ff', '#00e396', '#775dd0'],
        tooltip: {
            trigger: 'item',
            backgroundColor: 'rgba(255, 255, 255, 0.9)',
            borderColor: '#e2e8f0',
            borderWidth: 1,
            textStyle: {
                color: '#334155'
            },
            formatter: '{b}: {c} ({d}%)'
        },
        legend: {
            show: false 
        },
        graphic: [
           {
               type: 'text',
               left: 'center',
               top: 'center',
               style: {
                   text: total.toString(),
                   textAlign: 'center',
                   fill: '#333',
                   fontSize: 32, // Slightly larger
                   fontWeight: 'bold',
                   fontFamily: 'Inter, sans-serif'
               }
           },
           {
               type: 'text',
               left: 'center',
               top: '55%',
               style: {
                   text: '风险总数',
                   textAlign: 'center',
                   fill: '#94a3b8',
                   fontSize: 14, // Slightly larger
                   fontFamily: 'Inter, sans-serif'
               }
           }
        ],
        series: [
            {
                name: '风险来源',
                type: 'pie',
                // Reduced radius significantly to leave space for long leader lines and labels
                radius: ['45%', '58%'],
                center: ['50%', '50%'], // Ensure centered
                avoidLabelOverlap: true, 
                minAngle: 15, // Force small slices to have enough edge for the leader line
                itemStyle: {
                    borderRadius: 10,
                    borderColor: '#fff',
                    borderWidth: 2
                },
                label: {
                    show: true,
                    position: 'outside',
                    formatter: '{b}\n{d}%',
                    color: '#475569', 
                    fontWeight: 'bold',
                    fontSize: 14,
                    lineHeight: 20,
                    alignTo: 'labelLine',
                    // Allow text to overflow slightly if needed, but the smaller radius is the main fix
                    overflow: 'none' 
                },
                labelLine: {
                    show: true,
                    length: 15, // Reduced first segment slightly
                    length2: 25, // Kept second segment long for spacing
                    smooth: true,
                    lineStyle: {
                        color: '#cbd5e1',
                        width: 1
                    }
                },
                labelLayout: function (params) {
                    // Custom layout adjustment if needed, but default with smaller radius usually works best
                    return {
                        hideOverlap: false // Try to show all labels even if tight
                    };
                },
                data: chartData.length > 0 ? chartData : [{name: '暂无数据', value: 0, itemStyle: { color: '#e2e8f0' }}],
                // Disable entry animation when updating
                animationType: 'scale',
                animationEasing: 'elasticOut',
                animationDelay: function (idx) {
                    return Math.random() * 200;
                }
            }
        ]
    }
    
    // Use setOption with notMerge=false (default) to update data smoothly without full re-render
    myChart.setOption(option)
}

const initTrendChart = (chartData) => {
    if (!trendChartRef.value) return
    
    let myChart = trendChartInstance.value
    if (!myChart) {
        myChart = echarts.init(trendChartRef.value)
        trendChartInstance.value = myChart
    }

    // Check for empty data
    const isEmpty = !chartData || !chartData.labels || chartData.labels.length === 0

    if (isEmpty) {
        myChart.setOption({
            graphic: {
                type: 'text',
                left: 'center',
                top: 'middle',
                style: {
                    fill: '#94a3b8',
                    text: '暂无趋势数据',
                    fontSize: 14
                }
            },
            xAxis: { show: false },
            yAxis: { show: false },
            series: []
        })
        return
    }

    // Transform datasets for ECharts
    const series = chartData.datasets.map((ds, i) => ({
        name: ds.label,
        type: 'line',
        data: ds.data,
        smooth: true,
        // Fix for overlapping lines:
        // 1. Show symbols (dots)
        showSymbol: true,
        // 2. Different shapes sequence
        symbol: ['circle', 'rect', 'triangle', 'diamond', 'pin'][i % 5],
        // 3. Decreasing symbol size to "stack" visually or keep constant
        symbolSize: 8,
        lineStyle: {
            // 4. Varying width so lines behind are visible if wider
            // First series (bottom layer) gets widest, last series (top) gets thinnest
            width: Math.max(2, 5 - i), 
            shadowColor: 'rgba(99, 102, 241, 0.3)',
            shadowBlur: 10
        },
        itemStyle: {
            color: ds.borderColor || '#6366f1' // Use dataset color or default
        },
        areaStyle: {
            opacity: 0.1,
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: ds.borderColor || '#6366f1' },
                { offset: 1, color: 'rgba(255, 255, 255, 0)' }
            ])
        },
        emphasis: {
            focus: 'series',
            scale: true,
            lineStyle: { width: 5 } // Pop out on hover
        }
    }))

    const option = {
        grid: {
            left: '20',
            right: '25', // Increased right padding slightly
            top: '40',
            bottom: '20',
            containLabel: true
        },
        tooltip: {
            trigger: 'axis',
            backgroundColor: 'rgba(255, 255, 255, 0.95)',
            borderColor: '#e2e8f0',
            borderWidth: 1,
            textStyle: { color: '#334155' },
            padding: 12,
            axisPointer: {
                lineStyle: { color: '#94a3b8', width: 1, type: 'dashed' }
            }
        },
        legend: {
            data: series.map(s => s.name),
            right: 0,
            top: 0,
            icon: 'circle',
            itemGap: 20,
            textStyle: { color: '#64748b' }
        },
        xAxis: {
            show: true,
            type: 'category',
            data: chartData.labels,
            axisLine: { show: false },
            axisTick: { show: false },
            axisLabel: {
                color: '#94a3b8',
                margin: 15
            }
        },
        yAxis: {
            show: true,
            type: 'value',
            splitLine: {
                lineStyle: {
                    color: '#f1f5f9',
                    type: 'dashed'
                }
            },
            axisLabel: {
                color: '#94a3b8'
            }
        },
        series: series
    }

    myChart.setOption(option)
}

const socketController = ref(null)

// Resize observer
let resizeObserver = null

onMounted(async () => {
    // Initial Fetch
    await fetchStats()
    
    // Setup Polling
    pollingTimer = setInterval(fetchStats, 5000)

    socketController.value = createReconnectableWebSocket('/ws', {
        onOpen: () => console.log("Dashboard WS Connected"),
        onMessage: (event) => {
            try {
                const msg = JSON.parse(event.data)
                if (['new_item', 'item_updated', 'stats_update', 'analysis_complete'].includes(msg.type)) {
                    fetchStats()
                }
            } catch (e) {
                // ignore
            }
        },
        onClose: () => console.log("Dashboard WS Disconnected, retrying..."),
    })

    // Auto Resize
    resizeObserver = new ResizeObserver(() => {
        trendChartInstance.value?.resize()
        distChartInstance.value?.resize()
    })
    
    if (trendChartRef.value) resizeObserver.observe(trendChartRef.value.parentElement)
    if (distChartRef.value) resizeObserver.observe(distChartRef.value.parentElement)
})

onUnmounted(() => {
    if (pollingTimer) clearInterval(pollingTimer)
    trendChartInstance.value?.dispose()
    distChartInstance.value?.dispose()
    socketController.value?.close()
    if (resizeObserver) resizeObserver.disconnect()
})
</script>
