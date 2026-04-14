<template>
  <div class="w-full mx-auto transition-all duration-300 ease-in-out font-sans text-slate-800">
    
    <!-- Bento Grid Layout -->
    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-6 mb-8">
        
        <!-- Stat Card: Total -->
        <div @click="filters.risk_level = ''; search()" class="cursor-pointer col-span-1 bg-indigo-600 text-white p-8 rounded-[2.5rem] flex flex-col justify-between shadow-xl shadow-indigo-200/50 hover:scale-[1.02] transition-transform duration-300 relative overflow-hidden group">
             <div class="absolute -right-4 -bottom-8 text-white/10 rotate-12 transform group-hover:scale-110 transition-transform duration-500">
                 <DatabaseIcon class="w-32 h-32"/>
             </div>
             <div class="relative z-10">
                <div class="flex justify-between items-start mb-4">
                    <span class="text-white/90 text-xs font-black uppercase tracking-widest bg-white/20 px-2 py-1 rounded-lg backdrop-blur-sm">数据总量</span>
                    <ArrowUpRightIcon class="w-5 h-5 text-white/60" />
                </div>
                <span class="text-5xl font-black tracking-tighter">{{ animatedTotal }}</span>
                <p class="text-xs text-white/70 mt-2 font-bold">采集的新闻与条目</p>
             </div>
        </div>

        <!-- Stat Card: Pending (NEW) -->
        <div @click="filters.risk_level = 'NULL'; search()" class="cursor-pointer col-span-1 bg-slate-500 text-white p-8 rounded-[2.5rem] flex flex-col justify-between shadow-xl shadow-slate-200/50 hover:scale-[1.02] transition-transform duration-300 relative overflow-hidden group">
             <div class="absolute -right-4 -bottom-8 text-white/10 rotate-12 transform group-hover:scale-110 transition-transform duration-500">
                 <ClockIcon class="w-32 h-32"/>
             </div>
             <div class="relative z-10">
                <div class="flex justify-between items-start mb-4">
                    <span class="text-white/90 text-xs font-black uppercase tracking-widest bg-white/20 px-2 py-1 rounded-lg backdrop-blur-sm">待处理</span>
                    <ArrowUpRightIcon class="w-5 h-5 text-white/60" />
                </div>
                <span class="text-5xl font-black tracking-tighter">{{ animatedPending }}</span>
                <p class="text-xs text-white/70 mt-2 font-bold">等待 AI 分析</p>
             </div>
        </div>

        <!-- Stat Card: High Risk -->
        <div @click="filters.risk_level = 'HIGH'; search()" class="cursor-pointer col-span-1 bg-[#ff5252] text-white p-8 rounded-[2.5rem] flex flex-col justify-between shadow-xl shadow-rose-200/50 hover:scale-[1.02] transition-transform duration-300 relative overflow-hidden group">
             <div class="absolute -right-4 -bottom-8 text-white/10 rotate-12 transform group-hover:scale-110 transition-transform duration-500">
                 <AlertTriangleIcon class="w-32 h-32"/>
             </div>
             <div class="relative z-10">
                <div class="flex justify-between items-start mb-4">
                    <span class="text-white/90 text-xs font-black uppercase tracking-widest bg-white/20 px-2 py-1 rounded-lg backdrop-blur-sm">高风险</span>
                    <ArrowUpRightIcon class="w-5 h-5 text-white/60" />
                </div>
                <span class="text-5xl font-black tracking-tighter">{{ animatedHigh }}</span>
                <p class="text-xs text-white/70 mt-2 font-bold">需立即关注</p>
             </div>
        </div>

        <!-- Stat Card: Medium Risk (NEW) -->
        <div @click="filters.risk_level = 'MEDIUM'; search()" class="cursor-pointer col-span-1 bg-amber-500 text-white p-8 rounded-[2.5rem] flex flex-col justify-between shadow-xl shadow-amber-200/50 hover:scale-[1.02] transition-transform duration-300 relative overflow-hidden group">
             <div class="absolute -right-4 -bottom-8 text-white/10 rotate-12 transform group-hover:scale-110 transition-transform duration-500">
                 <AlertTriangleIcon class="w-32 h-32"/>
             </div>
             <div class="relative z-10">
                <div class="flex justify-between items-start mb-4">
                    <span class="text-white/90 text-xs font-black uppercase tracking-widest bg-white/20 px-2 py-1 rounded-lg backdrop-blur-sm">中风险</span>
                    <ArrowUpRightIcon class="w-5 h-5 text-white/60" />
                </div>
                <span class="text-5xl font-black tracking-tighter">{{ animatedMedium }}</span>
                <p class="text-xs text-white/70 mt-2 font-bold">需定去查看</p>
             </div>
        </div>

         <!-- Stat Card: Safe -->
        <div @click="filters.risk_level = 'LOW'; search()" class="cursor-pointer col-span-1 bg-[#00e396] text-white p-8 rounded-[2.5rem] flex flex-col justify-between shadow-xl shadow-emerald-200/50 hover:scale-[1.02] transition-transform duration-300 group relative overflow-hidden">
             <div class="absolute -right-4 -bottom-8 text-white/10 rotate-12 transform group-hover:scale-110 transition-transform duration-500">
                 <ShieldCheckIcon class="w-32 h-32"/>
             </div>
             <div class="relative z-10">
                <div class="mb-4 text-white/90 text-xs font-black uppercase tracking-widest bg-emerald-900/10 px-2 py-1 rounded-lg w-fit">安全/低风险</div>
                <span class="text-5xl font-black tracking-tighter">{{ animatedSafe }}</span>
                <p class="text-xs text-white/80 mt-2 font-bold">无合规问题</p>
             </div>
        </div>
    </div>

    <div class="sticky top-6 z-40 mb-8 select-none">
        <div class="backdrop-blur-xl bg-white/95 border border-slate-200/60 p-4 rounded-[2.5rem] shadow-2xl shadow-slate-200/40 flex flex-col gap-4 transition-all duration-300 hover:shadow-indigo-100/40">
            
            <!-- Tier 1: Search & Main Actions -->
            <div class="flex flex-col md:flex-row items-center gap-3">
                
                <!-- Select All (Pill style) -->
                <div v-if="isAdmin" @click="toggleAll" 
                     title="全选/取消全选"
                     class="hidden md:flex items-center gap-2 px-4 py-3 bg-slate-50 border border-slate-100 rounded-2xl cursor-pointer group transition-all hover:bg-indigo-50 hover:border-indigo-100">
                    <div class="w-5 h-5 rounded-full border-2 transition-all flex items-center justify-center"
                         :class="isAllSelected ? 'bg-indigo-600 border-indigo-600' : 'border-slate-300 bg-white group-hover:border-indigo-400'">
                         <div class="w-2 h-2 rounded-full bg-white transform transition-transform" :class="isAllSelected ? 'scale-100' : 'scale-0'"></div>
                    </div>
                    <span class="text-sm font-bold transition-colors" :class="isAllSelected ? 'text-indigo-700' : 'text-slate-500 group-hover:text-indigo-600'">全选</span>
                </div>

                <!-- Expanded Search Input -->
                <div class="flex-1 w-full relative group">
                    <SearchIcon class="absolute w-5 h-5 left-5 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-indigo-600 transition-colors duration-300"/>
                    <input class="w-full pl-14 pr-6 py-3.5 bg-slate-50 border border-transparent rounded-2xl text-slate-700 font-bold placeholder-slate-400 focus:bg-white focus:border-indigo-200 focus:ring-4 focus:ring-indigo-50 transition-all outline-none" 
                           type="text" 
                           placeholder="输入关键词，搜索标题或内容..." 
                           v-model="filters.keyword" 
                           @keyup.enter="search" />
                </div>

                <!-- Quick Actions (Icons) -->
                <div class="flex items-center gap-2 shrink-0">
                    <button @click="search" class="p-3.5 bg-slate-100 hover:bg-slate-200 text-slate-600 rounded-2xl transition-all active:scale-95 group" title="立即查询">
                        <SearchIcon class="w-5 h-5 group-hover:scale-110"/>
                    </button>
                    <button @click="refresh" class="p-3.5 bg-slate-100 hover:bg-slate-200 text-slate-600 rounded-2xl transition-all active:scale-95 group" title="刷新数据">
                        <RefreshCwIcon class="w-5 h-5 group-hover:rotate-180 transition-transform duration-500"/>
                    </button>
                    <button @click="resetFilters" class="p-3.5 bg-slate-100 hover:bg-slate-200 text-slate-600 rounded-2xl transition-all active:scale-95 group" title="清空筛选器">
                        <RotateCcwIcon class="w-5 h-5 group-hover:-rotate-90 transition-transform duration-500"/>
                    </button>
                    
                    <div v-if="isAdmin" class="h-8 w-px bg-slate-200 mx-1 hidden md:block"></div>

                    <!-- AI & Management -->
                    <div v-if="isAdmin" class="flex items-center gap-2">
                         <button @click="openAiConfigModal" 
                            title="AI 智能分析"
                            :disabled="analyzing"
                            class="h-12 px-6 rounded-2xl font-bold text-sm shadow-sm transition-all flex items-center gap-2"
                            :class="analyzing ? 'bg-slate-100 text-slate-400 cursor-not-allowed' : 'bg-slate-900 text-white hover:bg-indigo-900 hover:shadow-indigo-200 hover:shadow-lg'">
                             <BotIcon class="w-5 h-5" :class="{'animate-bounce': analyzing}"/>
                             <span>{{ analyzing ? `分析中...` : (selectionCount > 0 ? `AI分析 (${selectionCount})` : 'AI 分析') }}</span>
                         </button>

                         <button @click="openKeywordModal" class="h-12 px-4 rounded-2xl bg-white border border-slate-200 hover:border-indigo-300 hover:text-indigo-600 text-slate-600 font-bold text-sm shadow-sm transition-all flex items-center gap-2" title="管理关键词库">
                             <Edit3Icon class="w-4 h-4"/>
                             <span class="hidden lg:inline">关键词管理</span>
                         </button>

                         <button @click="toggleRecycleBin" 
                            :title="isInRecycleBin ? '返回列表' : '查看回收站'"
                            class="h-12 w-12 rounded-2xl shadow-sm transition-all flex items-center justify-center"
                            :class="isInRecycleBin ? 'bg-amber-100 text-amber-600 hover:bg-amber-200' : 'bg-slate-100 hover:bg-slate-200 text-slate-600'">
                            <ArrowRightIcon v-if="isInRecycleBin" class="w-5 h-5"/>
                            <RecycleIcon v-else class="w-5 h-5"/>
                         </button>
                    </div>
                </div>
            </div>

            <!-- Tier 2: Refined Filters -->
            <div class="flex flex-wrap items-center gap-3 border-t border-slate-100 pt-3">
                <!-- Advanced Selects -->
                <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 flex-1 min-w-[300px]">
                    <div class="relative group">
                        <select v-model="filters.source" @change="page = 1; search()" class="w-full appearance-none bg-slate-50 hover:bg-indigo-50/50 border border-transparent hover:border-indigo-100 rounded-xl px-5 py-3 text-sm font-bold text-slate-600 focus:ring-4 focus:ring-indigo-50 transition-all outline-none cursor-pointer">
                            <option value="">🛰️ 所有数据源</option>
                            <option v-for="source in sourceOptions" :key="source" :value="source">{{ formatSourceLabel(source) }}</option>
                        </select>
                        <ChevronDownIcon class="absolute right-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 pointer-events-none group-hover:text-indigo-400"/>
                    </div>

                    <div class="relative group">
                        <select v-model="filters.risk_level" @change="page = 1; search()" class="w-full appearance-none bg-slate-50 hover:bg-indigo-50/50 border border-transparent hover:border-indigo-100 rounded-xl px-4 py-3 text-sm font-bold text-slate-600 focus:ring-4 focus:ring-indigo-50 transition-all outline-none cursor-pointer truncate pr-10">
                            <option value="">🛡️ 所有优先级 ({{ stats.total }})</option>
                            <option value="NULL">⏳ 待处理 ({{ stats.pending }})</option>
                            <option value="HIGH">🔴 高风险 ({{ stats.high }})</option>
                            <option value="MEDIUM">🟠 中风险 ({{ stats.medium }})</option>
                            <option value="LOW">🟢 低风险 ({{ stats.low }})</option>
                        </select>
                        <ChevronDownIcon class="absolute right-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 pointer-events-none group-hover:text-indigo-400"/>
                    </div>

                    <div class="relative group">
                        <select v-model="filters.matched_keywords" @change="page = 1; search()" class="w-full appearance-none bg-slate-50 hover:bg-indigo-50/50 border border-transparent hover:border-indigo-100 rounded-xl px-4 py-3 text-sm font-bold text-slate-600 focus:ring-4 focus:ring-indigo-50 transition-all outline-none cursor-pointer truncate pr-10">
                            <option value="">🏷️ 所有匹配关键词</option>
                            <option v-for="kw in matchedKeywordOptions" :key="kw" :value="kw">{{ kw }}</option>
                        </select>
                        <ChevronDownIcon class="absolute right-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 pointer-events-none group-hover:text-indigo-400"/>
                    </div>
                </div>

                <!-- Date Range Section -->
                <div class="flex items-center gap-2 bg-slate-50 border border-slate-100 rounded-xl px-1 py-1 min-w-[320px] transition-all focus-within:ring-4 focus-within:ring-indigo-50 focus-within:border-indigo-100 group">
                    <input v-model="filters.start_date" @change="page = 1; search()" type="date" class="bg-transparent border-none rounded-lg px-3 py-2 text-xs font-bold text-slate-600 hover:text-indigo-600 transition-colors focus:ring-0 outline-none w-full" />
                    <span class="text-slate-300 font-bold text-xs shrink-0">至</span>
                    <input v-model="filters.end_date" @change="page = 1; search()" type="date" class="bg-transparent border-none rounded-lg px-3 py-2 text-xs font-bold text-slate-600 hover:text-indigo-600 transition-colors focus:ring-0 outline-none w-full" />
                    <div class="h-4 w-px bg-slate-200 mx-1 hidden sm:block"></div>
                    <div class="px-3 shrink-0">
                         <ClockIcon class="w-4 h-4 text-slate-300 group-hover:text-indigo-400 transition-colors" />
                    </div>
                </div>

                <!-- Batch Actions (Display inside Tier 2 when selecting) -->
                <div v-if="isAdmin && selectedItems.length > 0 && !analyzing" class="ml-auto flex gap-2 animate-in fade-in slide-in-from-right-2">
                     <template v-if="isInRecycleBin">
                         <button @click="batchRestore" class="h-10 px-4 bg-emerald-500 hover:bg-emerald-600 text-white rounded-xl shadow-lg shadow-emerald-100 transition-all active:scale-95 flex items-center gap-2 text-xs font-bold">
                            <RotateCcwIcon class="w-4 h-4"/>
                            <span>恢复</span>
                         </button>
                         <button @click="batchPermanentDelete" class="h-10 px-4 bg-rose-500 hover:bg-rose-600 text-white rounded-xl shadow-lg shadow-rose-100 transition-all active:scale-95 flex items-center gap-2 text-xs font-bold">
                            <XIcon class="w-4 h-4"/>
                            <span>永久删除</span>
                         </button>
                     </template>
                     <template v-else>
                         <button @click="batchSoftDelete" class="h-10 px-4 bg-rose-500 hover:bg-rose-600 text-white rounded-xl shadow-lg shadow-rose-100 transition-all active:scale-95 flex items-center gap-2 text-xs font-bold">
                            <Trash2Icon class="w-4 h-4"/>
                            <span>批量删除 ({{ selectAllMode ? filteredTotal : selectedItems.length }})</span>
                         </button>
                     </template>
                </div>
            </div>
        </div>
    </div>

    <!-- Select All Banner -->
    <div v-if="isAdmin && isAllSelected && filteredTotal > items.length && !selectAllMode" class="mb-4 mx-4 md:mx-0 animate-fade-in">
        <div class="bg-indigo-50 border border-indigo-100 rounded-xl p-3 text-center text-sm text-indigo-800">
            <span class="font-bold">已选择本页 {{ items.length }} 条数据。</span>
            <button @click="selectAllPages" class="font-black underline hover:text-indigo-600 ml-2">
                点击这里选择全部 {{ filteredTotal }} 条匹配数据
            </button>
        </div>
    </div>
    
    <div v-if="isAdmin && selectAllMode" class="mb-4 mx-4 md:mx-0 animate-fade-in">
        <div class="bg-emerald-50 border border-emerald-100 rounded-xl p-3 text-center text-sm text-emerald-800">
            <span class="font-bold">已选择全部 {{ filteredTotal }} 条数据。</span>
            <button @click="clearSelection" class="font-black underline hover:text-emerald-600 ml-2">
                清除选择
            </button>
        </div>
    </div>
    <div class="mb-4 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3">
        <div class="flex flex-wrap items-center gap-3 text-sm text-slate-500 font-bold">
            <span>搜索结果 {{ filteredTotal }} 条记录</span>
            <span class="text-slate-300">|</span>
            <span>数据更新时间：{{ formatDateTime(lastUpdated) }}</span>
        </div>
        <div class="flex flex-wrap items-center gap-2">
            <select v-model="sortBy" @change="page = 1; search()" class="appearance-none bg-white border border-slate-200 hover:border-indigo-200 rounded-2xl px-5 py-3 text-sm font-bold text-slate-600 focus:ring-2 focus:ring-indigo-100 outline-none min-w-[190px]">
                <option v-for="option in sortOptions" :key="option.value" :value="option.value">{{ option.label }}</option>
            </select>
            <select v-model.number="pageSize" @change="page = 1; search()" class="appearance-none bg-white border border-slate-200 hover:border-indigo-200 rounded-2xl px-5 py-3 text-sm font-bold text-slate-600 focus:ring-2 focus:ring-indigo-100 outline-none min-w-[120px]">
                <option :value="10">10 / 页</option>
                <option :value="20">20 / 页</option>
                <option :value="50">50 / 页</option>
                <option :value="100">100 / 页</option>
            </select>
        </div>
    </div>

     <!-- Bento List Container (Replaces Table) -->
    <div class="flex flex-col gap-4 min-h-[600px] font-['Outfit'] relative">
        <!-- Loading Overlay -->
        <div v-if="loading" class="absolute inset-0 z-30 bg-white/50 backdrop-blur-sm rounded-[2rem] flex items-center justify-center transition-all duration-300">
             <div class="flex flex-col items-center">
                 <RefreshCwIcon class="w-10 h-10 text-indigo-600 animate-spin mb-4" />
                 <span class="text-slate-500 font-bold text-sm animate-pulse">正在加载数据...</span>
             </div>
        </div>
        
        <!-- List Header Removed -->

        <div v-for="item in items" :key="item.id" 
             class="group bg-white rounded-[2rem] p-6 shadow-sm border border-slate-100/60 hover:shadow-xl hover:shadow-indigo-100/50 hover:border-indigo-100 transition-all duration-300 relative">
             
             <!-- Top Row: Checkbox + Title + Meta -->
             <div class="flex items-start gap-4 mb-3">
                 <!-- Custom Checkbox -->
                 <div v-if="isAdmin" class="pt-1.5 shrink-0" @click="toggleSelection(item.id)">
                     <div class="w-5 h-5 rounded-full border-2 cursor-pointer transition-all flex items-center justify-center"
                          :class="selectedItems.includes(item.id) ? 'bg-indigo-600 border-indigo-600 shadow-md shadow-indigo-200' : 'border-slate-200 bg-slate-50 group-hover:border-indigo-300'">
                          <div class="w-2 h-2 rounded-full bg-white transform scale-0 transition-transform" :class="{'scale-100': selectedItems.includes(item.id)}"></div>
                     </div>
                 </div>

                 <!-- Content -->
                 <div class="flex-1 min-w-0">
                     <div class="flex justify-between items-start">
                         <h3 class="text-lg font-bold text-indigo-600 hover:underline cursor-pointer tracking-tight mb-1 leading-snug">{{ item.title }}</h3>
                         <div class="flex items-center gap-3 shrink-0 ml-4">
                             <!-- Risk Badge (Outlined) -->
                             <span class="px-2.5 py-1 rounded-lg text-[11px] font-bold border"
                                   :class="{
                                      'bg-rose-50 border-rose-200 text-rose-600': item.risk_level === 'HIGH',
                                      'bg-amber-50 border-amber-200 text-amber-600': item.risk_level === 'MEDIUM',
                                      'bg-emerald-50 border-emerald-200 text-emerald-600': item.risk_level === 'LOW',
                                      'bg-slate-50 border-slate-200 text-slate-500': !item.risk_level || item.risk_level === 'NULL'
                                   }">
                                   {{ getRiskLabel(item.risk_level) }}
                             </span>
                             <!-- Date -->
                             <span class="text-xs font-bold text-slate-300 tabular-nums">{{ formatDate(item.publish_date || item.crawled_at) }}</span>
                         </div>
                     </div>
                     
                     <!-- Summary -->
                     <p class="text-slate-500 text-sm mt-1 mb-4 leading-relaxed line-clamp-2">
                        <span v-if="item.summary || item.content">{{ stripHtml(item.summary || item.content) }}</span>
                        <span v-else class="text-slate-300 italic">暂无详细摘要内容...</span>
                     </p>

                     <!-- Bottom Row: Tags & Actions -->
                     <div class="flex items-center justify-between pt-2 border-t border-slate-50/50">
                         <!-- Tags -->
                         <div class="flex items-center gap-2 overflow-hidden h-8">
                             <span class="shrink-0 px-3 py-1 rounded-md bg-indigo-50 border border-indigo-100 text-indigo-600 text-xs font-bold">{{ formatSourceLabel(item.source_agency) }}</span>
                             <template v-if="item.keywords">
                                <span v-for="kw in item.keywords.split(',').slice(0, 2)" :key="kw" class="shrink-0 px-3 py-1 rounded-md bg-violet-50 border border-violet-100 text-violet-700 text-xs font-bold max-w-[140px] truncate" :title="kw.trim()">
                                    匹配: {{ kw.trim() }}
                                </span>
                             </template>
                             
                             <template v-if="item.affected_products">
                                <span v-for="(prod, idx) in item.affected_products.split(',')" :key="idx" 
                                      v-show="idx < 2"
                                      class="shrink-0 px-3 py-1 rounded-md bg-amber-50 border border-amber-100 text-amber-700 text-xs font-bold max-w-[120px] truncate" :title="prod.trim()">
                                    {{ prod.trim() }}
                                </span>
                                <span v-if="item.affected_products.split(',').length > 2" class="shrink-0 px-2 py-1 rounded-md bg-slate-50 text-slate-400 text-xs font-bold">+{{ item.affected_products.split(',').length - 2 }}</span>
                             </template>
                             <span v-else class="px-3 py-1 rounded-md bg-slate-50 border border-slate-100 text-slate-400 text-xs font-bold">一般工业品</span>
                         </div>

                         <!-- Actions -->
                         <div class="flex items-center gap-6 opacity-0 group-hover:opacity-100 transition-opacity duration-300">
                             <button @click.stop="viewDetails(item)" class="flex items-center gap-1.5 text-xs font-bold text-indigo-500 hover:text-indigo-700 transition-colors">
                                 <span>查看详情</span>
                                 <ChevronRightIcon class="w-3.5 h-3.5"/>
                             </button>
                             <button v-if="isAdmin" @click="openEdit(item)" class="flex items-center gap-1.5 text-xs font-bold text-slate-400 hover:text-indigo-600 transition-colors" title="修改属性">
                                 <Edit3Icon class="w-3.5 h-3.5"/>
                                 <span>修改</span>
                             </button>
                             
                             <template v-if="isAdmin && isInRecycleBin">
                                 <button @click="restoreItem(item)" class="flex items-center gap-1.5 text-xs font-bold text-slate-400 hover:text-emerald-600 transition-colors" title="恢复">
                                     <RotateCcwIcon class="w-3.5 h-3.5"/>
                                     <span>恢复</span>
                                 </button>
                                 <button @click="permanentDeleteItem(item)" class="flex items-center gap-1.5 text-xs font-bold text-slate-400 hover:text-rose-600 transition-colors" title="彻底删除">
                                     <XIcon class="w-3.5 h-3.5"/>
                                     <span>彻底删除</span>
                                 </button>
                             </template>
                             <template v-else-if="isAdmin">
                                <button @click="softDeleteItem(item)" class="flex items-center gap-1.5 text-xs font-bold text-slate-400 hover:text-rose-600 transition-colors" title="删除">
                                     <Trash2Icon class="w-3.5 h-3.5"/>
                                     <span>删除</span>
                                 </button>
                             </template>
                         </div>
                     </div>
                 </div>
             </div>
        </div>

        <!-- Empty State -->
        <div v-if="items.length === 0 && !loading" class="bg-white rounded-[2.5rem] p-24 text-center border border-slate-100 shadow-sm flex flex-col items-center mt-4">
             <div class="w-24 h-24 bg-slate-50 rounded-[2rem] flex items-center justify-center mb-6 shadow-inner animate-pulse">
                 <SearchIcon class="w-10 h-10 text-slate-300"/>
             </div>
             <span class="font-black text-xl text-slate-300 mb-2">暂无数据</span>
             <button @click="refresh" class="text-indigo-600 font-bold hover:underline">刷新重试</button>
        </div>



    </div>

    <!-- Bottom Pagination (Sticky) -->
    <div class="mt-8 flex flex-row items-center justify-center gap-3 select-none px-4 py-2 sticky bottom-6 z-40 bg-white/90 backdrop-blur-xl border border-white/40 shadow-2xl rounded-full w-fit mx-auto transition-all duration-300" 
         v-if="filteredTotal > 0">
        
        <!-- Pager -->
        <div class="flex items-center gap-1">
            <button 
                @click="page > 1 && (page--, search())" 
                :disabled="page === 1"
                class="w-8 h-8 flex items-center justify-center rounded-full text-slate-500 hover:bg-slate-100 hover:text-indigo-600 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
                title="上一页"
            >
                <ChevronLeftIcon class="w-5 h-5"/>
            </button>

            <template v-for="(p, i) in displayedPages" :key="p === '...' ? 'dots' + i : p">
                <button 
                    v-if="p !== '...'"
                    @click="page !== p && (page = p, search())"
                    class="w-8 h-8 flex items-center justify-center rounded-full text-sm font-bold transition-all"
                    :class="page === p ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-200 scale-105' : 'text-slate-500 hover:bg-slate-100 hover:text-indigo-600'"
                >
                    {{ p }}
                </button>
                <span v-else class="w-8 h-8 flex items-center justify-center text-slate-300">...</span>
            </template>

            <button 
                @click="page < totalPages && (page++, search())" 
                :disabled="page >= totalPages"
                class="w-8 h-8 flex items-center justify-center rounded-full text-slate-500 hover:bg-slate-100 hover:text-indigo-600 disabled:opacity-30 disabled:cursor-not-allowed transition-colors"
                title="下一页"
            >
                <ChevronRightIcon class="w-5 h-5"/>
            </button>
        </div>

        <!-- Minimal Go Input & Button -->
        <div class="relative flex items-center gap-1 border-l border-slate-200 pl-3 ml-2">
             <input 
                type="number" 
                min="1" 
                :max="totalPages"
                :placeholder="page"
                v-model="targetPage"
                @keydown.enter="jumpPage"
                @keydown="(e) => ['e', 'E', '+', '-', '.'].includes(e.key) && e.preventDefault()"
                class="w-10 h-8 text-center bg-transparent hover:bg-slate-50 focus:bg-white border border-transparent focus:border-indigo-200 rounded-lg text-sm font-bold text-slate-700 focus:outline-none focus:ring-2 focus:ring-indigo-100 transition-all placeholder-slate-300 no-spinner appearance-none"
            >
            <button 
                @click="jumpPage"
                class="w-8 h-8 flex items-center justify-center rounded-full text-indigo-500 hover:bg-indigo-50 hover:text-indigo-600 transition-colors"
                title="Go"
            >
                <ArrowRightIcon class="w-4 h-4 text-indigo-500" />
            </button>
        </div>
    </div>

    <!-- Modals -->
    <!-- Detail Modal -->
    <HighRiskDetailModal
        :open="showDetailModal"
        :item="currentItem"
        variant="news"
        edit-label="编辑属性"
        :show-edit="isAdmin"
        @close="showDetailModal = false"
        @edit="handleDetailEdit"
    />

    <!-- Edit Modal -->
    <div v-if="showEditModal && isAdmin" class="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-sm transition-opacity" @click.self="showEditModal = false">
        <div class="bg-white rounded-[2rem] w-full max-w-sm overflow-hidden shadow-2xl animate-scale-up">
            <div class="p-6 text-center">
                <div class="w-16 h-16 bg-indigo-50 text-indigo-600 rounded-2xl flex items-center justify-center mx-auto mb-4">
                    <Edit3Icon class="w-8 h-8"/>
                </div>
                <h3 class="text-xl font-black text-slate-800 mb-2">修改风险等级</h3>
                <p class="text-slate-400 text-sm font-bold mb-6">请评估该条目的合规风险程度</p>
                
                <div class="space-y-3">
                    <label class="flex items-center gap-3 p-3 rounded-xl border-2 cursor-pointer transition-all hover:bg-rose-50" :class="editForm.risk_level === 'HIGH' ? 'border-rose-500 bg-rose-50' : 'border-slate-100'">
                        <input type="radio" v-model="editForm.risk_level" value="HIGH" class="w-5 h-5 text-rose-600 focus:ring-rose-500 border-gray-300">
                        <span class="font-bold text-slate-700" :class="{'text-rose-600': editForm.risk_level === 'HIGH'}">🔴 高风险 (High Risk)</span>
                    </label>
                    <label class="flex items-center gap-3 p-3 rounded-xl border-2 cursor-pointer transition-all hover:bg-amber-50" :class="editForm.risk_level === 'MEDIUM' ? 'border-amber-500 bg-amber-50' : 'border-slate-100'">
                        <input type="radio" v-model="editForm.risk_level" value="MEDIUM" class="w-5 h-5 text-amber-600 focus:ring-amber-500 border-gray-300">
                        <span class="font-bold text-slate-700" :class="{'text-amber-600': editForm.risk_level === 'MEDIUM'}">🟠 中风险 (Medium Risk)</span>
                    </label>
                    <label class="flex items-center gap-3 p-3 rounded-xl border-2 cursor-pointer transition-all hover:bg-emerald-50" :class="editForm.risk_level === 'LOW' ? 'border-emerald-500 bg-emerald-50' : 'border-slate-100'">
                        <input type="radio" v-model="editForm.risk_level" value="LOW" class="w-5 h-5 text-emerald-600 focus:ring-emerald-500 border-gray-300">
                        <span class="font-bold text-slate-700" :class="{'text-emerald-600': editForm.risk_level === 'LOW'}">🟢 低风险 (Low Risk)</span>
                    </label>
                    <label class="flex items-center gap-3 p-3 rounded-xl border-2 cursor-pointer transition-all hover:bg-slate-50" :class="editForm.risk_level === 'NULL' ? 'border-slate-400 bg-slate-50' : 'border-slate-100'">
                        <input type="radio" v-model="editForm.risk_level" value="NULL" class="w-5 h-5 text-slate-600 focus:ring-slate-500 border-gray-300">
                        <span class="font-bold text-slate-700">⚪ 待处理 (Pending)</span>
                    </label>
                </div>
            </div>
            <div class="p-4 border-t border-slate-100 bg-slate-50/50 flex gap-3">
                <button @click="showEditModal = false" class="flex-1 py-3.5 rounded-xl bg-white border border-slate-200 hover:bg-slate-50 text-slate-600 font-bold transition-all">取消</button>
                <button @click="saveEdit" class="flex-1 py-3.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold shadow-lg shadow-indigo-500/30 transition-all">保存修改</button>
            </div>
        </div>
    </div>

    <div v-if="showKeywordModal && isAdmin" class="fixed inset-0 z-[70] flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-sm" @click.self="showKeywordModal = false">
        <div class="bg-white rounded-[2rem] w-full max-w-3xl max-h-[88vh] overflow-hidden shadow-2xl flex flex-col animate-scale-up">
            <div class="p-6 border-b border-slate-100 flex items-start justify-between">
                <div>
                    <h3 class="text-xl font-black text-slate-800">关键词管理</h3>
                    <p class="text-sm text-slate-400 font-bold mt-1">管理认证新闻关键词，并同步到本地文件</p>
                </div>
                <button @click="showKeywordModal = false" class="p-2 hover:bg-slate-100 rounded-full text-slate-400 hover:text-slate-600">
                    <XIcon class="w-5 h-5"/>
                </button>
            </div>
            <div class="p-6 flex-1 overflow-y-auto space-y-5">
                <div class="flex flex-col md:flex-row gap-3">
                    <button @click="initNewsKeywordsFromFile" class="px-4 py-3 rounded-2xl bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold text-sm">从文件初始化关键词</button>
                    <button @click="fetchNewsKeywords" class="px-4 py-3 rounded-2xl bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold text-sm">刷新关键词</button>
                    <button @click="syncNewsKeywordsToFile" class="px-4 py-3 rounded-2xl bg-indigo-50 hover:bg-indigo-100 text-indigo-700 font-bold text-sm">同步到文件</button>
                </div>
                <div class="flex gap-3">
                    <input v-model="newNewsKeyword" @keyup.enter="addNewsKeyword" type="text" placeholder="添加认证关键词，如 FCC、RED、RoHS" class="flex-1 px-5 py-3.5 bg-slate-50 border-none rounded-2xl text-sm font-bold text-slate-700 focus:ring-2 focus:ring-indigo-100 outline-none" />
                    <button @click="addNewsKeyword" class="px-5 py-3.5 rounded-2xl bg-slate-900 hover:bg-slate-800 text-white font-bold text-sm">添加关键词</button>
                </div>
                <div class="flex items-center justify-between text-sm font-bold text-slate-500">
                    <span>关键词列表 ({{ newsKeywords.length }} 个)</span>
                    <span>{{ keywordLoading ? '加载中...' : '已加载' }}</span>
                </div>
                <div v-if="newsKeywords.length === 0 && !keywordLoading" class="bg-slate-50 rounded-[1.5rem] p-10 text-center text-slate-400 font-bold">暂无关键词</div>
                <div v-else class="grid grid-cols-1 md:grid-cols-2 gap-3">
                    <div v-for="kw in newsKeywords" :key="kw.id" class="flex items-center justify-between gap-3 px-4 py-3 rounded-2xl border border-slate-100 bg-white shadow-sm">
                        <div class="min-w-0">
                            <div class="text-sm font-black text-slate-700 truncate">{{ kw.keyword }}</div>
                            <div class="text-xs text-slate-400 font-bold">{{ formatDateTime(kw.created_at) }}</div>
                        </div>
                        <button @click="deleteNewsKeyword(kw.id)" class="px-3 py-2 rounded-xl bg-rose-50 hover:bg-rose-100 text-rose-600 font-bold text-xs">删除</button>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <div v-if="showAiModal && isAdmin" class="fixed inset-0 z-[70] flex items-center justify-center p-4 bg-slate-900/50 backdrop-blur-sm" @click.self="showAiModal = false">
        <div class="bg-white rounded-[2rem] w-full max-w-2xl overflow-hidden shadow-2xl animate-scale-up">
            <div class="p-6 border-b border-slate-100 flex items-start justify-between">
                <div>
                    <h3 class="text-xl font-black text-slate-800">AI 判断配置</h3>
                    <p class="text-sm text-slate-400 font-bold mt-1">按当前筛选结果或勾选数据执行 AI 分析</p>
                </div>
                <button @click="showAiModal = false" class="p-2 hover:bg-slate-100 rounded-full text-slate-400 hover:text-slate-600">
                    <XIcon class="w-5 h-5"/>
                </button>
            </div>
            <div class="p-6 space-y-5">
                <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                        <label class="block text-sm font-black text-slate-500 mb-2">分析范围</label>
                        <select v-model="aiConfig.scope" class="w-full px-4 py-3.5 bg-slate-50 rounded-2xl text-sm font-bold text-slate-700 border-none focus:ring-2 focus:ring-indigo-100 outline-none">
                            <option value="selected" :disabled="selectedItems.length === 0 || selectAllMode">勾选数据 ({{ selectedItems.length }})</option>
                            <option value="filtered">当前筛选结果 ({{ filteredTotal }})</option>
                        </select>
                    </div>
                    <div>
                        <label class="block text-sm font-black text-slate-500 mb-2">风险等级</label>
                        <select v-model="aiConfig.risk_level" class="w-full px-4 py-3.5 bg-slate-50 rounded-2xl text-sm font-bold text-slate-700 border-none focus:ring-2 focus:ring-indigo-100 outline-none">
                            <option value="">全部等级</option>
                            <option value="NULL">待处理</option>
                            <option value="HIGH">高风险</option>
                            <option value="MEDIUM">中风险</option>
                            <option value="LOW">低风险</option>
                        </select>
                    </div>
                    <div>
                        <label class="block text-sm font-black text-slate-500 mb-2">数据源</label>
                        <select v-model="aiConfig.source" class="w-full px-4 py-3.5 bg-slate-50 rounded-2xl text-sm font-bold text-slate-700 border-none focus:ring-2 focus:ring-indigo-100 outline-none">
                            <option value="">全部数据源</option>
                            <option v-for="source in sourceOptions" :key="source" :value="source">{{ formatSourceLabel(source) }}</option>
                        </select>
                    </div>
                    <div>
                        <label class="block text-sm font-black text-slate-500 mb-2">判断方式</label>
                        <select v-model="aiConfig.mode" class="w-full px-4 py-3.5 bg-slate-50 rounded-2xl text-sm font-bold text-slate-700 border-none focus:ring-2 focus:ring-indigo-100 outline-none">
                            <option value="fixed">指定数量</option>
                            <option value="all">异步全部（上限 500）</option>
                        </select>
                    </div>
                </div>
                <div v-if="aiConfig.mode === 'fixed'">
                    <label class="block text-sm font-black text-slate-500 mb-2">判断数量</label>
                    <input v-model.number="aiConfig.limit" type="number" min="1" max="100" class="w-full px-4 py-3.5 bg-slate-50 rounded-2xl text-sm font-bold text-slate-700 border-none focus:ring-2 focus:ring-indigo-100 outline-none" />
                </div>
                <div class="rounded-2xl border border-indigo-100 bg-indigo-50/70 px-4 py-4 text-sm font-medium text-slate-600 leading-relaxed">
                    AI 将基于当前筛选条件、数据源和关键词，对认证新闻执行批量判断。指定数量模式上限 100，异步全部模式上限 500。
                </div>
            </div>
            <div class="p-4 border-t border-slate-100 bg-slate-50/50 flex justify-end gap-3">
                <button @click="showAiModal = false" class="px-5 py-3 rounded-xl bg-white border border-slate-200 hover:bg-slate-50 text-slate-600 font-bold text-sm">取消</button>
                <button @click="runAIAnalysis" class="px-5 py-3 rounded-xl bg-slate-900 hover:bg-slate-800 text-white font-bold text-sm">执行AI判断</button>
            </div>
        </div>
    </div>

    <!-- Toast Notification -->
    <div v-if="toast.show" class="fixed top-24 right-6 z-[100] animate-fade-in-right">
        <div class="bg-white border-l-4 rounded-lg shadow-2xl p-4 flex items-center gap-3 min-w-[300px]"
             :class="toast.type === 'error' ? 'border-rose-500' : (toast.type === 'warning' ? 'border-amber-500' : 'border-indigo-500')">
            <div class="p-1 rounded-full" :class="toast.type === 'error' ? 'bg-rose-100 text-rose-600' : (toast.type === 'warning' ? 'bg-amber-100 text-amber-600' : 'bg-indigo-100 text-indigo-600')">
                <BotIcon class="w-5 h-5"/>
            </div>
            <div>
                <h4 class="font-bold text-slate-800 text-sm">{{ toast.type === 'error' ? '操作失败' : '系统消息' }}</h4>
                <p class="text-xs text-slate-500 font-medium">{{ toast.message }}</p>
            </div>
        </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, reactive, computed, watch } from 'vue'
import axios from 'axios'
import { createReconnectableWebSocket } from '../utils/websocket'
import { SearchIcon, ChevronLeftIcon, ChevronRightIcon, ChevronDownIcon, ArrowRightIcon, RefreshCwIcon, RotateCcwIcon, XIcon, BotIcon, DatabaseIcon, AlertTriangleIcon, ArrowUpRightIcon, EyeIcon, Edit3Icon, Trash2Icon, ActivityIcon, ShieldCheckIcon, ClockIcon, TrashIcon, RecycleIcon } from 'lucide-vue-next'
import { formatSourceLabel } from '../utils/sourceLabels'
import { isAdmin } from '../utils/auth'
import HighRiskDetailModal from '../components/HighRiskDetailModal.vue'

const items = ref([])
const loading = ref(false)
const analyzing = ref(false)
const analysisProgress = reactive({ current: 0, total: 0 })
const page = ref(1)
const targetPage = ref(null)
const pageSize = ref(10)
const sortBy = ref('publish_desc')
const filteredTotal = ref(0)
const selectAllMode = ref(false)
const stats = reactive({ total: 0, high: 0, medium: 0, low: 0, pending: 0 })
const filters = reactive({
  keyword: '',
  risk_level: '',
  source: '',
  matched_keywords: '',
  start_date: '',
  end_date: ''
})
const selectedItems = ref([])
const isInRecycleBin = ref(false)
const sourceOptions = ref([])
const matchedKeywordOptions = ref([])
const lastUpdated = ref('')
const showKeywordModal = ref(false)
const showAiModal = ref(false)
const keywordLoading = ref(false)
const newsKeywords = ref([])
const newNewsKeyword = ref('')
const aiConfig = reactive({
  scope: 'filtered',
  risk_level: '',
  source: '',
  mode: 'fixed',
  limit: 10
})
let pollingTimer = null

// --- Animation Helper ---
function useAnimatedNumber(targetValue) {
  const current = ref(0)
  
  watch(targetValue, (newVal) => {
    const start = current.value
    const end = newVal
    const duration = 1000
    const startTime = performance.now()

    const animate = (time) => {
      const elapsed = time - startTime
      const progress = Math.min(elapsed / duration, 1)
      const ease = 1 - Math.pow(1 - progress, 4)
      current.value = Math.floor(start + (end - start) * ease)

      if (progress < 1) requestAnimationFrame(animate)
      else current.value = end
    }
    requestAnimationFrame(animate)
  }, { immediate: true })

  return current
}

// Animated Stats
const animatedTotal = useAnimatedNumber(() => stats.total)
const animatedHigh = useAnimatedNumber(() => stats.high)
const animatedMedium = useAnimatedNumber(() => stats.medium)
const animatedPending = useAnimatedNumber(() => stats.pending)
const animatedSafe = useAnimatedNumber(() => stats.low)

const sortOptions = [
  { value: 'publish_desc', label: '按发布时间排序' },
  { value: 'publish_asc', label: '发布时间最早' },
  { value: 'updated_desc', label: '按抓取时间排序' },
  { value: 'updated_asc', label: '抓取时间最早' },
  { value: 'risk_desc', label: '按风险优先排序' }
]

const formatDateTime = (d) => d ? new Date(d).toLocaleString('zh-CN') : '暂无'

// Pagination Computed
const totalPages = computed(() => Math.ceil(filteredTotal.value / pageSize.value) || 1)
const startRecord = computed(() => filteredTotal.value === 0 ? 0 : (page.value - 1) * pageSize.value + 1)
const endRecord = computed(() => Math.min(page.value * pageSize.value, filteredTotal.value))
const selectionCount = computed(() => selectAllMode.value ? filteredTotal.value : selectedItems.value.length)

const displayedPages = computed(() => {
    const total = totalPages.value
    const current = page.value
    const delta = 2 // Number of pages to show on each side of current
    const range = []
    const rangeWithDots = []
    let l

    range.push(1)

    if (total <= 1) return range

    for (let i = current - delta; i <= current + delta; i++) {
        if (i < total && i > 1) {
            range.push(i)
        }
    }
    range.push(total)

    for (let i of range) {
        if (l) {
            if (i - l === 2) {
                rangeWithDots.push(l + 1)
            } else if (i - l !== 1) {
                rangeWithDots.push('...')
            }
        }
        rangeWithDots.push(i)
        l = i
    }

    return rangeWithDots
})

const formatDate = (d) => d ? new Date(d).toLocaleDateString('zh-CN') : '-'

const getRiskLabel = (val) => {
    switch(val) {
        case 'HIGH': return '高风险'
        case 'MEDIUM': return '中风险'
        case 'LOW': return '低风险'
        default: return '待处理'
    }
}

const stripHtml = (html) => {
    if (!html) return ''
    const tmp = document.createElement('DIV')
    tmp.innerHTML = html
    return tmp.textContent || tmp.innerText || ''
}

const fetchStats = async () => {
    try {
        const params = {
          keyword: filters.keyword || undefined,
          country: filters.source || undefined,
          start_date: filters.start_date || undefined,
          end_date: filters.end_date || undefined,
        }
        
        const res = await axios.get('/api/dashboard/stats', { params })
        Object.assign(stats, res.data)
    } catch(e) { 
        console.error(e) 
        showToast('获取统计数据失败: ' + e.message, 'error')
    }
}

const fetchFilterOptions = async () => {
    try {
        const res = await axios.get('/api/news/filter-options')
        sourceOptions.value = res.data.sources || []
        matchedKeywordOptions.value = res.data.matched_keywords || []
        lastUpdated.value = res.data.last_updated || ''
    } catch (e) {
        console.error('Failed to fetch filter options', e)
    }
}

const fetchNewsKeywords = async () => {
    keywordLoading.value = true
    try {
        const res = await axios.get('/api/news/keywords')
        newsKeywords.value = res.data.keywords || []
    } catch (e) {
        console.error('Failed to fetch news keywords', e)
        showToast('获取关键词失败', 'error')
    } finally {
        keywordLoading.value = false
    }
}

const openKeywordModal = async () => {
    if (!isAdmin.value) return
    showKeywordModal.value = true
    await fetchNewsKeywords()
}

const addNewsKeyword = async () => {
    if (!isAdmin.value) return
    const keyword = newNewsKeyword.value.trim()
    if (!keyword) return
    try {
        await axios.post('/api/news/keywords', { keyword })
        newNewsKeyword.value = ''
        await fetchNewsKeywords()
        await fetchFilterOptions()
        showToast('关键词已添加', 'success')
    } catch (e) {
        console.error(e)
        showToast('添加关键词失败', 'error')
    }
}

const deleteNewsKeyword = async (id) => {
    if (!isAdmin.value) return
    try {
        await axios.delete(`/api/news/keywords/${id}`)
        await fetchNewsKeywords()
        await fetchFilterOptions()
        showToast('关键词已删除', 'success')
    } catch (e) {
        console.error(e)
        showToast('删除关键词失败', 'error')
    }
}

const initNewsKeywordsFromFile = async () => {
    if (!isAdmin.value) return
    try {
        await axios.post('/api/news/keywords/init-from-file')
        await fetchNewsKeywords()
        await fetchFilterOptions()
        showToast('已从文件初始化关键词', 'success')
    } catch (e) {
        console.error(e)
        showToast('初始化关键词失败', 'error')
    }
}

const syncNewsKeywordsToFile = async () => {
    if (!isAdmin.value) return
    try {
        await axios.post('/api/news/keywords/sync-to-file')
        showToast('关键词已同步到文件', 'success')
    } catch (e) {
        console.error(e)
        showToast('同步关键词失败', 'error')
    }
}

const openAiConfigModal = () => {
    if (!isAdmin.value) return
    aiConfig.scope = selectAllMode.value ? 'filtered' : (selectedItems.value.length > 0 ? 'selected' : 'filtered')
    aiConfig.risk_level = filters.risk_level || ''
    aiConfig.source = filters.source || ''
    aiConfig.mode = selectAllMode.value ? 'all' : 'fixed'
    aiConfig.limit = Math.min(filteredTotal.value || 10, 100) || 10
    showAiModal.value = true
}

const jumpPage = (e) => {
    // Extract value safely (handle native event vs synthetic obj)
    let rawVal = e.target ? e.target.value : e
    if (!rawVal && targetPage.value) rawVal = targetPage.value
    
    let val = parseInt(rawVal)
    const max = totalPages.value
    
    if (isNaN(val) || val < 1) val = 1
    
    let adjusted = false
    if (val > max) {
        val = max
        adjusted = true
    }
    
    // Feedback
    if (adjusted) {
        showToast(`已为您跳转至最后一页 (第 ${max} 页)`, 'info')
    } else if (val !== parseInt(rawVal)) {
        // e.g. inputted non-numeric chars or 0
        showToast(`已修正页码`, 'info')
    }

    page.value = val
    
    // Clear input to show ghost placeholder (current page)
    targetPage.value = null
    
    // Force DOM update if event target is the input
    if (e.target && e.target.tagName === 'INPUT') {
        e.target.value = ''
        e.target.blur() // Optional: blur to show placeholder clearly if stuck
    }
    
    search()
}

const search = async (arg = false) => {
    // Handle Event objects passed by Vue handlers
    const isBackground = typeof arg === 'boolean' ? arg : false

    if (!isBackground) loading.value = true
    // Update stats based on filters (excluding risk level)
    if (!isBackground) fetchStats()
    // Capture selection intent BEFORE fetching new data
    // If user had "Select All Pages" (Global) OR just "Select All on Page" (Local) active,
    // they expect the new result set to be selected as well.
    const shouldKeepSelection = selectAllMode.value || isAllSelected.value

    try {
        const res = await axios.post('/api/news/search', {
            keyword: filters.keyword,
            risk_level: filters.risk_level || null,
            source: filters.source || null,
            matched_keywords: filters.matched_keywords || null,
            start_date: filters.start_date || null,
            end_date: filters.end_date || null,
            sort_by: sortBy.value,
            page: page.value,
            page_size: pageSize.value,
            is_deleted: isInRecycleBin.value
        })
        items.value = res.data.items
        filteredTotal.value = res.data.total
        lastUpdated.value = res.data.last_updated || lastUpdated.value
        
        // Restore selection state
        if (shouldKeepSelection) {
            // Select all items on the new page
            selectedItems.value = items.value.map(i => i.id)
            // Note: We do NOT force selectAllMode = true here. 
            // If it was just local page select, we keep it local.
            // If it was global, it stays global (logic check: selectAllMode.value wasn't changed to false)
        } else {
            selectedItems.value = []
            selectAllMode.value = false
        }
        // if (!isBackground) {
        //    const container = document.getElementById('main-scroll-container')
        //    if (container) container.scrollTo({ top: 0, behavior: 'smooth' })
        //    else window.scrollTo({ top: 0, behavior: 'smooth' })
        // }
    } catch(e) { console.error(e) } finally { 
        if (!isBackground) loading.value = false 
    }
}

const checkAnalysisStatus = async () => {
    try {
        const res = await axios.get('/api/analysis/status')
        analyzing.value = res.data.isRunning
    } catch (e) { console.error("Failed to check analysis status", e) }
}

const refresh = async () => {
    await fetchFilterOptions()
    await fetchStats()
    await checkAnalysisStatus()
    search()
}

const resetFilters = async () => {
    filters.keyword = ''
    filters.risk_level = ''
    filters.source = ''
    filters.matched_keywords = ''
    filters.start_date = ''
    filters.end_date = ''
    sortBy.value = 'publish_desc'
    page.value = 1
    pageSize.value = 10
    targetPage.value = null
    selectedItems.value = []
    selectAllMode.value = false
    await refresh()
}

const isAllSelected = computed(() => items.value.length > 0 && selectedItems.value.length === items.value.length)

const toggleAll = () => {
    if (!isAdmin.value) return
    if (isAllSelected.value) {
        selectedItems.value = []
        selectAllMode.value = false
    } else {
        selectedItems.value = items.value.map(i => i.id)
    }
}

const selectAllPages = () => {
    if (!isAdmin.value) return
    selectAllMode.value = true
}

const clearSelection = () => {
    if (!isAdmin.value) return
    selectedItems.value = []
    selectAllMode.value = false
}

const toggleSelection = (id) => {
    if (!isAdmin.value) return
    if (selectAllMode.value) {
         // If unchecking one in All Mode, we exit All Mode but keep others?
         // Simpler: Exit All Mode, keep current page selected except this one.
         selectAllMode.value = false
         // We only know IDs of current page. So we revert to current page selection.
         selectedItems.value = items.value.map(i => i.id).filter(pid => pid !== id)
         return
    }
    
    const idx = selectedItems.value.indexOf(id)
    if (idx > -1) selectedItems.value.splice(idx, 1)
    else selectedItems.value.push(id)
}

// Toast State
const toast = reactive({ show: false, message: '', type: 'info' })
const showToast = (msg, type='info') => {
    toast.message = msg
    toast.type = type
    toast.show = true
    setTimeout(() => toast.show = false, 3000)
}

const runAIAnalysis = async () => {
    if (!isAdmin.value) return
    const useSelectedScope = !selectAllMode.value && aiConfig.scope === 'selected' && selectedItems.value.length > 0
    const analyzeAllFiltered = aiConfig.mode === 'all'
    const limit = analyzeAllFiltered ? 500 : Math.min(100, Math.max(1, Number(aiConfig.limit || 10)))
    if (!useSelectedScope && filteredTotal.value === 0) return
    
    analyzing.value = true
    showAiModal.value = false
    // Immediate feedback
    showToast('AI分析请求已发送，正在后台处理...', 'info')
    
    try {
        await axios.post('/api/news/analyze', {
            ids: useSelectedScope ? selectedItems.value : [],
            all_selected: !useSelectedScope,
            keyword: filters.keyword,
            risk_level: aiConfig.risk_level || null,
            source: aiConfig.source || null,
            matched_keywords: filters.matched_keywords || null,
            start_date: filters.start_date || null,
            end_date: filters.end_date || null,
            limit
        })
        
        // Clear selection to avoid confusion, but keep analyzing state valid until verified (or just keep it simple)
        selectedItems.value = []
        selectAllMode.value = false
        // refresh() // Let WS handling or manual refresh handle updates to avoid jumping
        
    } catch (e) {
        showToast('请求失败: ' + e.message, 'error')
        console.error(e)
        analyzing.value = false
        analysisProgress.current = 0
        analysisProgress.total = 0
    }
}

const stopAnalysis = async () => {
    if (!isAdmin.value) return
    try {
        await axios.post('/api/news/stop-analysis')
        showToast('已请求停止分析', 'warning')
        analyzing.value = false
    } catch (e) {
        console.error(e)
    }
}

const showDetailModal = ref(false)
const showEditModal = ref(false)
const currentItem = ref({})
const editForm = reactive({ risk_level: 'NULL' })

const viewDetails = (item) => {
    currentItem.value = item
    showDetailModal.value = true
}

const handleDetailEdit = (item) => {
    showDetailModal.value = false
    openEdit(item)
}

const startEdit = (item) => {
    // Alias to openEdit for compatibility if needed, or remove if unused
    openEdit(item)
}

const openEdit = (item) => {
    if (!isAdmin.value) return
    currentItem.value = item
    editForm.risk_level = item.risk_level || 'NULL'
    showEditModal.value = true
}

const saveEdit = async () => {
    if (!isAdmin.value) return
    if (!currentItem.value.id) return
    try {
        await axios.put(`/api/news/${currentItem.value.id}`, {
            risk_level: editForm.risk_level
        })
        // Update local
        const idx = items.value.findIndex(i => i.id === currentItem.value.id)
        if (idx !== -1) items.value[idx].risk_level = editForm.risk_level
        
        showEditModal.value = false
        // Refresh stats to reflect change
        fetchStats()
    } catch(e) {
        alert('保存失败: ' + e.message)
    }
}

const toggleRecycleBin = () => {
    if (!isAdmin.value) return
    isInRecycleBin.value = !isInRecycleBin.value
    page.value = 1
    selectedItems.value = []
    selectAllMode.value = false
    search()
}

const softDeleteItem = async (item) => {
    if (!isAdmin.value) return
    try {
        await axios.delete(`/api/news/${item.id}`)
        items.value = items.value.filter(i => i.id !== item.id)
        showToast('已移入回收站', 'success')
        fetchStats()
    } catch(e) {
        showToast('操作失败: ' + e.message, 'error')
    }
}

const restoreItem = async (item) => {
    if (!isAdmin.value) return
    try {
        await axios.post(`/api/news/${item.id}/restore`)
        items.value = items.value.filter(i => i.id !== item.id)
        showToast('已恢复条目', 'success')
        fetchStats()
    } catch(e) {
        showToast('恢复失败: ' + e.message, 'error')
    }
}

const permanentDeleteItem = async (item) => {
    if (!isAdmin.value) return
    try {
        await axios.delete(`/api/news/${item.id}/permanent`)
        items.value = items.value.filter(i => i.id !== item.id)
        showToast('彻底删除成功', 'success')
        fetchStats()
    } catch(e) {
        showToast('删除失败: ' + e.message, 'error')
    }
}

const batchSoftDelete = async () => {
    if (!isAdmin.value) return
    const ids = selectAllMode.value ? [] : selectedItems.value
    if (ids.length === 0 && !selectAllMode.value) return
    
    
    try {
        await axios.post('/api/news/batch-delete', {
            ids: ids,
            permanent: false,
            all_selected: selectAllMode.value,
            filters: { ...filters, is_deleted: isInRecycleBin.value }
        })
        selectedItems.value = []
        selectAllMode.value = false
        showToast('批量移入回收站成功', 'success')
        search()
        fetchStats()
    } catch(e) {
        showToast('操作失败: ' + e.message, 'error')
    }
}

const batchRestore = async () => {
    if (!isAdmin.value) return
    const ids = selectAllMode.value ? [] : selectedItems.value
    if (ids.length === 0 && !selectAllMode.value) return
    
    try {
        await axios.post('/api/news/batch-restore', {
             ids: ids,
             all_selected: selectAllMode.value,
             filters: { ...filters, is_deleted: isInRecycleBin.value }
        })
        selectedItems.value = []
        selectAllMode.value = false
        showToast('批量恢复成功', 'success')
        search()
        fetchStats()
    } catch(e) {
        showToast('操作失败: ' + e.message, 'error')
    }
}

const batchPermanentDelete = async () => {
    if (!isAdmin.value) return
    const ids = selectAllMode.value ? [] : selectedItems.value
    if (ids.length === 0 && !selectAllMode.value) return
    
    
    try {
        await axios.post('/api/news/batch-delete', {
            ids: ids,
            permanent: true,
            all_selected: selectAllMode.value,
            filters: { ...filters, is_deleted: isInRecycleBin.value }
        })
        selectedItems.value = []
        selectAllMode.value = false
        showToast('批量彻底删除成功', 'success')
        search()
        fetchStats()
    } catch(e) {
        showToast('操作失败: ' + e.message, 'error')
    }
}

const copyLink = (text) => {
    navigator.clipboard.writeText(text)
    alert('链接已复制')
}

let socketController = null

onMounted(() => {
    refresh()
    
    // Start Polling for Real-time Stats (every 3 seconds)
    pollingTimer = setInterval(fetchStats, 3000)
    
    socketController = createReconnectableWebSocket('/ws', {
        onOpen: () => {
            console.log("WebSocket Connected")
        },
        onMessage: (event) => {
            try {
                const msg = JSON.parse(event.data)
                if (msg.type === 'new_item') {
                    fetchStats()

                    const isFirstPage = page.value === 1
                    const noFilters = !filters.keyword && !filters.risk_level && !filters.source && !filters.matched_keywords && !filters.start_date && !filters.end_date && !isInRecycleBin.value

                    if (isFirstPage && noFilters) {
                        const newItem = msg.data
                        if (!newItem.id) newItem.id = Date.now()
                        
                        items.value.unshift(newItem)
                        
                        if (items.value.length > pageSize.value) {
                            items.value.pop()
                        }
                        
                        filteredTotal.value++
                    } else if (noFilters) {
                        filteredTotal.value++
                    }
                } else if (msg.type === 'stats_update') {
                   fetchStats()
                } else if (msg.type === 'analysis_progress') {
                    analysisProgress.current = msg.data.current
                    analysisProgress.total = msg.data.total
                    if (!analyzing.value) analyzing.value = true
                } else if (msg.type === 'auto_analysis_queued') {
                    const queuedTotal = msg.data?.queued_total || msg.data?.count || 0
                    showToast(`爬虫已完成，${queuedTotal} 条数据已加入自动 AI 分析队列`, 'info')
                } else if (msg.type === 'auto_analysis_started') {
                    const count = msg.data?.count || 0
                    analyzing.value = true
                    analysisProgress.current = 0
                    analysisProgress.total = count
                    showToast(`已自动开始 AI 分析，本次处理 ${count} 条数据`, 'success')
                } else if (msg.type === 'item_updated') {
                     const idx = items.value.findIndex(i => i.id === msg.data.id)
                     if (idx !== -1) {
                         items.value[idx].risk_level = msg.data.risk_level
                         if (msg.data.affected_products) {
                             items.value[idx].affected_products = msg.data.affected_products
                         }
                     }
                     fetchStats()
                } else if (msg.type === 'analysis_complete') {
                     analyzing.value = false
                     analysisProgress.current = 0
                     analysisProgress.total = 0
                     showToast('AI 分析已完成', 'success')
                     refresh()
                }
            } catch (e) {
                console.error("WS Error:", e)
            }
        },
        onClose: () => {
            console.log("WebSocket Disconnected, retrying...")
        },
    })
})

onUnmounted(() => {
    if (pollingTimer) clearInterval(pollingTimer)
    socketController?.close()
})
</script>

<style scoped>
/* Chrome, Safari, Edge, Opera */
.no-spinner::-webkit-outer-spin-button,
.no-spinner::-webkit-inner-spin-button {
  -webkit-appearance: none;
  margin: 0;
}

/* Firefox */
.no-spinner {
  -moz-appearance: textfield;
  appearance: textfield;
}
</style>
