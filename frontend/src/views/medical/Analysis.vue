<template>
  <div class="h-full flex flex-col bg-white/60 backdrop-blur-xl rounded-3xl shadow-sm border border-white/60 overflow-hidden">
    <!-- Top Tabs Navigation -->
    <div class="px-4 lg:px-6 pt-5 pb-0">
        <div class="overflow-x-auto no-scrollbar">
            <nav class="inline-flex min-w-max space-x-2 bg-white/50 p-1.5 rounded-2xl backdrop-blur-sm shadow-inner" aria-label="Tabs">
                <button 
                    v-for="tab in tabs" 
                    :key="tab.id"
                    @click="activeTab = tab.id"
                    class="whitespace-nowrap py-1.5 px-4 lg:py-2 lg:px-5 text-[13px] lg:text-[14px] font-bold transition-all duration-300 rounded-xl"
                    :class="activeTab === tab.id ? 'bg-indigo-600 text-white shadow-md shadow-indigo-500/30' : 'text-slate-500 hover:text-slate-800 hover:bg-white/80'"
                >
                    {{ tab.name }}
                </button>
            </nav>
        </div>
    </div>

    <div v-if="activeTab === 'ai_judgement'" class="flex-1 overflow-y-auto px-6 py-6 space-y-6 scrollbar-gutter-stable relative">
        
        <!-- Header Banner -->
        <div class="bg-gradient-to-r from-indigo-500 via-purple-500 to-pink-500 rounded-2xl p-5 text-white flex justify-between items-center shadow-lg shadow-indigo-500/20 relative overflow-hidden group">
            <div class="absolute inset-0 bg-white/10 opacity-0 group-hover:opacity-100 transition-opacity duration-500"></div>
            <div class="absolute -right-10 -top-10 w-40 h-40 bg-white/10 rounded-full blur-2xl group-hover:bg-white/20 transition-all duration-700 pointer-events-none"></div>
            
            <div class="flex items-center gap-3 relative z-10">
                <div class="w-10 h-10 bg-white/20 rounded-xl flex items-center justify-center backdrop-blur-md shadow-inner text-xl">
                    🤖
                </div>
                <div>
                    <h2 class="text-lg font-black tracking-tight">智能 AI 判断</h2>
                    <p class="text-indigo-100 text-xs mt-0.5 opacity-90 font-medium tracking-wide">AI-Powered Compliance Risk Analysis</p>
                </div>
            </div>
            <div class="flex gap-2 text-[13px] font-bold relative z-10">
                <span class="bg-black/20 backdrop-blur-md border border-white/10 px-4 py-1.5 rounded-xl flex items-center gap-2">
                    <span class="w-1.5 h-1.5 rounded-full bg-red-400"></span>
                    {{ blacklist.length }} 个黑名单
                </span>
                <span class="bg-white text-indigo-700 shadow-md px-4 py-1.5 rounded-xl flex items-center gap-2">
                    <span class="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
                    {{ whitelist.length }} 个白名单
                </span>
            </div>

            <div v-if="analysisStatus.visible" class="mt-5 rounded-2xl border px-4 py-3 flex items-center justify-between gap-4"
                 :class="{
                    'bg-indigo-50 border-indigo-100 text-indigo-700': analysisStatus.type === 'running',
                    'bg-emerald-50 border-emerald-100 text-emerald-700': analysisStatus.type === 'success',
                    'bg-amber-50 border-amber-100 text-amber-700': analysisStatus.type === 'empty',
                    'bg-rose-50 border-rose-100 text-rose-700': analysisStatus.type === 'error',
                 }">
                <div class="min-w-0">
                    <p class="text-[13px] font-bold">{{ analysisStatus.title }}</p>
                    <p class="text-[12px] font-medium mt-0.5 opacity-80">{{ analysisStatus.message }}</p>
                </div>
                <div v-if="analysisStatus.type === 'running'" class="text-[12px] font-black shrink-0">
                    {{ analysisProgress.current }}/{{ analysisProgress.total }}
                </div>
            </div>
        </div>

        <!-- ========================================== -->
        <!-- 1. DATA MONITORING DASHBOARD (NEW)         -->
        <!-- ========================================== -->

        <!-- Global Stats Overview -->
        <div class="bg-white/90 backdrop-blur-xl border border-white shadow-sm rounded-3xl p-8 relative transition-all hover:shadow-md">
            <h2 class="text-center text-[15px] font-bold text-slate-800 mb-8 tracking-widest">数据统计概览</h2>
            
            <div class="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-y-10 xl:gap-0 relative">
                
                <!-- 1: Recall (Rose) -->
                <div class="flex flex-col items-center justify-center text-center px-4 xl:border-r border-transparent xl:border-slate-100 last:border-0 relative group">
                    <h3 class="text-[14px] font-[600] text-slate-500 mb-3 group-hover:text-slate-700 transition-colors tracking-wide">召回记录</h3>
                    <div class="flex items-center justify-center gap-1.5 mb-5">
                        <AlertTriangleIcon class="w-5 h-5 text-rose-500" />
                        <span class="text-[28px] font-black text-rose-500 tracking-tight">{{ dashboardStats.overview.RECALL.total.toLocaleString() }}</span>
                    </div>
                    <div class="flex flex-col gap-2.5 w-[90px]">
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-rose-100 rounded-[14px] bg-white text-[13px] font-bold text-rose-500 shadow-[0_1px_2px_rgba(244,63,94,0.05)]"><span class="scale-95">高:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.RECALL.HIGH }}</span></div>
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-amber-100 rounded-[14px] bg-white text-[13px] font-bold text-amber-500 shadow-[0_1px_2px_rgba(245,158,11,0.05)]"><span class="scale-95">中:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.RECALL.MEDIUM }}</span></div>
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-emerald-100 rounded-[14px] bg-white text-[13px] font-bold text-emerald-500 shadow-[0_1px_2px_rgba(16,185,129,0.05)]"><span class="scale-95">低:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.RECALL.LOW }}</span></div>
                    </div>
                </div>
                <!-- 2: Application (Blue) -->
                <div class="flex flex-col items-center justify-center text-center px-4 xl:border-r border-transparent xl:border-slate-100 last:border-0 relative group">
                    <h3 class="text-[14px] font-[600] text-slate-500 mb-3 group-hover:text-slate-700 transition-colors tracking-wide">申请记录</h3>
                    <div class="flex items-center justify-center gap-1.5 mb-5">
                        <FlaskConicalIcon class="w-5 h-5 text-blue-500" />
                        <span class="text-[28px] font-black text-blue-500 tracking-tight">{{ dashboardStats.overview.APPLICATION.total.toLocaleString() }}</span>
                    </div>
                    <div class="flex flex-col gap-2.5 w-[90px]">
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-rose-100 rounded-[14px] bg-white text-[13px] font-bold text-rose-500 shadow-[0_1px_2px_rgba(244,63,94,0.05)]"><span class="scale-95">高:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.APPLICATION.HIGH }}</span></div>
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-amber-100 rounded-[14px] bg-white text-[13px] font-bold text-amber-500 shadow-[0_1px_2px_rgba(245,158,11,0.05)]"><span class="scale-95">中:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.APPLICATION.MEDIUM }}</span></div>
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-emerald-100 rounded-[14px] bg-white text-[13px] font-bold text-emerald-500 shadow-[0_1px_2px_rgba(16,185,129,0.05)]"><span class="scale-95">低:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.APPLICATION.LOW }}</span></div>
                    </div>
                </div>
                <!-- 3: Event (Amber) -->
                <div class="flex flex-col items-center justify-center text-center px-4 xl:border-r border-transparent xl:border-slate-100 last:border-0 relative group">
                    <h3 class="text-[14px] font-[600] text-slate-500 mb-3 group-hover:text-slate-700 transition-colors tracking-wide">事件报告</h3>
                    <div class="flex items-center justify-center gap-1.5 mb-5">
                        <BellIcon class="w-5 h-5 text-amber-500" />
                        <span class="text-[28px] font-black text-amber-500 tracking-tight">{{ dashboardStats.overview.EVENT.total.toLocaleString() }}</span>
                    </div>
                    <div class="flex flex-col gap-2.5 w-[90px]">
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-rose-100 rounded-[14px] bg-white text-[13px] font-bold text-rose-500 shadow-[0_1px_2px_rgba(244,63,94,0.05)]"><span class="scale-95">高:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.EVENT.HIGH }}</span></div>
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-amber-100 rounded-[14px] bg-white text-[13px] font-bold text-amber-500 shadow-[0_1px_2px_rgba(245,158,11,0.05)]"><span class="scale-95">中:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.EVENT.MEDIUM }}</span></div>
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-emerald-100 rounded-[14px] bg-white text-[13px] font-bold text-emerald-500 shadow-[0_1px_2px_rgba(16,185,129,0.05)]"><span class="scale-95">低:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.EVENT.LOW }}</span></div>
                    </div>
                </div>
                <!-- 4: Registration (Green) -->
                <div class="flex flex-col items-center justify-center text-center px-4 xl:border-r border-transparent xl:border-slate-100 last:border-0 relative group">
                    <h3 class="text-[14px] font-[600] text-slate-500 mb-3 group-hover:text-slate-700 transition-colors tracking-wide">注册记录</h3>
                    <div class="flex items-center justify-center gap-1.5 mb-5">
                        <FileCheckIcon class="w-5 h-5 text-emerald-500" />
                        <span class="text-[28px] font-black text-emerald-500 tracking-tight">{{ dashboardStats.overview.REGISTRATION.total.toLocaleString() }}</span>
                    </div>
                    <div class="flex flex-col gap-2.5 w-[90px]">
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-rose-100 rounded-[14px] bg-white text-[13px] font-bold text-rose-500 shadow-[0_1px_2px_rgba(244,63,94,0.05)]"><span class="scale-95">高:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.REGISTRATION.HIGH }}</span></div>
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-amber-100 rounded-[14px] bg-white text-[13px] font-bold text-amber-500 shadow-[0_1px_2px_rgba(245,158,11,0.05)]"><span class="scale-95">中:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.REGISTRATION.MEDIUM }}</span></div>
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-emerald-100 rounded-[14px] bg-white text-[13px] font-bold text-emerald-500 shadow-[0_1px_2px_rgba(16,185,129,0.05)]"><span class="scale-95">低:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.REGISTRATION.LOW }}</span></div>
                    </div>
                </div>
                <!-- 5: Guidance (Purple) -->
                <div class="flex flex-col items-center justify-center text-center px-4 xl:border-r border-transparent xl:border-slate-100 last:border-0 relative group">
                    <h3 class="text-[14px] font-[600] text-slate-500 mb-3 group-hover:text-slate-700 transition-colors tracking-wide">指导文档</h3>
                    <div class="flex items-center justify-center gap-1.5 mb-5">
                        <BookOpenIcon class="w-5 h-5 text-purple-500" />
                        <span class="text-[28px] font-black text-purple-500 tracking-tight">{{ dashboardStats.overview.GUIDANCE.total.toLocaleString() }}</span>
                    </div>
                    <div class="flex flex-col gap-2.5 w-[90px]">
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-rose-100 rounded-[14px] bg-white text-[13px] font-bold text-rose-500 shadow-[0_1px_2px_rgba(244,63,94,0.05)]"><span class="scale-95">高:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.GUIDANCE.HIGH }}</span></div>
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-amber-100 rounded-[14px] bg-white text-[13px] font-bold text-amber-500 shadow-[0_1px_2px_rgba(245,158,11,0.05)]"><span class="scale-95">中:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.GUIDANCE.MEDIUM }}</span></div>
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-emerald-100 rounded-[14px] bg-white text-[13px] font-bold text-emerald-500 shadow-[0_1px_2px_rgba(16,185,129,0.05)]"><span class="scale-95">低:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.GUIDANCE.LOW }}</span></div>
                    </div>
                </div>
                <!-- 6: Customs (Teal) -->
                <div class="flex flex-col items-center justify-center text-center px-4 relative group">
                    <h3 class="text-[14px] font-[600] text-slate-500 mb-3 group-hover:text-slate-700 transition-colors tracking-wide">海关案例</h3>
                    <div class="flex items-center justify-center gap-1.5 mb-5">
                        <GlobeIcon class="w-5 h-5 text-teal-500" />
                        <span class="text-[28px] font-black text-teal-500 tracking-tight">{{ dashboardStats.overview.CUSTOMS.total.toLocaleString() }}</span>
                    </div>
                    <div class="flex flex-col gap-2.5 w-[90px]">
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-rose-100 rounded-[14px] bg-white text-[13px] font-bold text-rose-500 shadow-[0_1px_2px_rgba(244,63,94,0.05)]"><span class="scale-95">高:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.CUSTOMS.HIGH }}</span></div>
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-amber-100 rounded-[14px] bg-white text-[13px] font-bold text-amber-500 shadow-[0_1px_2px_rgba(245,158,11,0.05)]"><span class="scale-95">中:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.CUSTOMS.MEDIUM }}</span></div>
                        <div class="flex items-center justify-between px-3 py-1 border-2 border-emerald-100 rounded-[14px] bg-white text-[13px] font-bold text-emerald-500 shadow-[0_1px_2px_rgba(16,185,129,0.05)]"><span class="scale-95">低:</span> <span class="text-[15px] font-[800]">{{ dashboardStats.overview.CUSTOMS.LOW }}</span></div>
                    </div>
                </div>

            </div>
        </div>

        <!-- Regional Distribution Cards -->
        <!-- Regional Distribution Cards -->
        <div class="flex overflow-x-auto gap-6 pb-6 pt-2 snap-x custom-scrollbar rounded-xl">
            
            <!-- US Card -->
            <div class="shrink-0 w-[280px] sm:w-[300px] bg-white/90 backdrop-blur-xl border border-white shadow-sm rounded-3xl p-6 transition-all hover:shadow-md hover:-translate-y-1 snap-start">
                <div class="flex justify-between items-center mb-6">
                    <h3 class="text-[15px] font-black text-slate-800 tracking-wide">美国 (US)</h3>
                    <div class="px-3 py-1 bg-[#2563eb] text-white rounded-[10px] text-[13px] font-bold shadow-sm">{{ dashboardStats.regions.US.total || 0 }}</div>
                </div>
                <div class="space-y-4">
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">指导文档</span>
                        <span class="text-[15px] font-[800] text-purple-600">{{ dashboardStats.regions.US.GUIDANCE.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">召回记录</span>
                        <span class="text-[15px] font-[800] text-rose-500">{{ dashboardStats.regions.US.RECALL.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">注册记录</span>
                        <span class="text-[15px] font-[800] text-emerald-500">{{ dashboardStats.regions.US.REGISTRATION.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors py-1">
                        <span class="text-[13px] font-[600] text-slate-500">海关案例</span>
                        <span class="text-[15px] font-[800] text-teal-500">{{ dashboardStats.regions.US.CUSTOMS.toLocaleString() }}</span>
                    </div>
                </div>
            </div>

            <!-- CN Card -->
            <div class="shrink-0 w-[280px] sm:w-[300px] bg-white/90 backdrop-blur-xl border border-white shadow-sm rounded-3xl p-6 transition-all hover:shadow-md hover:-translate-y-1 snap-start">
                <div class="flex justify-between items-center mb-6">
                    <h3 class="text-[15px] font-black text-slate-800 tracking-wide">中国 (CN)</h3>
                    <div class="px-3 py-1 bg-[#2563eb] text-white rounded-[10px] text-[13px] font-bold shadow-sm">{{ dashboardStats.regions.CN.total || 0 }}</div>
                </div>
                <div class="space-y-4">
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">指导文档</span>
                        <span class="text-[15px] font-[800] text-purple-600">{{ dashboardStats.regions.CN.GUIDANCE.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">召回记录</span>
                        <span class="text-[15px] font-[800] text-rose-500">{{ dashboardStats.regions.CN.RECALL.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">注册记录</span>
                        <span class="text-[15px] font-[800] text-emerald-500">{{ dashboardStats.regions.CN.REGISTRATION.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors py-1">
                        <span class="text-[13px] font-[600] text-slate-500">海关案例</span>
                        <span class="text-[15px] font-[800] text-teal-500">{{ dashboardStats.regions.CN.CUSTOMS.toLocaleString() }}</span>
                    </div>
                </div>
            </div>
            
            <!-- EU Card -->
            <div class="shrink-0 w-[280px] sm:w-[300px] bg-white/90 backdrop-blur-xl border border-white shadow-sm rounded-3xl p-6 transition-all hover:shadow-md hover:-translate-y-1 snap-start">
                <div class="flex justify-between items-center mb-6">
                    <h3 class="text-[15px] font-black text-slate-800 tracking-wide">欧盟 (EU)</h3>
                    <div class="px-3 py-1 bg-[#2563eb] text-white rounded-[10px] text-[13px] font-bold shadow-sm">{{ dashboardStats.regions.EU.total || 0 }}</div>
                </div>
                <div class="space-y-4">
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">指导文档</span>
                        <span class="text-[15px] font-[800] text-purple-600">{{ dashboardStats.regions.EU.GUIDANCE.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">召回记录</span>
                        <span class="text-[15px] font-[800] text-rose-500">{{ dashboardStats.regions.EU.RECALL.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">注册记录</span>
                        <span class="text-[15px] font-[800] text-emerald-500">{{ dashboardStats.regions.EU.REGISTRATION.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors py-1">
                        <span class="text-[13px] font-[600] text-slate-500">海关案例</span>
                        <span class="text-[15px] font-[800] text-teal-500">{{ dashboardStats.regions.EU.CUSTOMS.toLocaleString() }}</span>
                    </div>
                </div>
            </div>

            <!-- TW Card -->
            <div class="shrink-0 w-[280px] sm:w-[300px] bg-white/90 backdrop-blur-xl border border-white shadow-sm rounded-3xl p-6 transition-all hover:shadow-md hover:-translate-y-1 snap-start">
                <div class="flex justify-between items-center mb-6">
                    <h3 class="text-[15px] font-black text-slate-800 tracking-wide">台湾地区 (TW)</h3>
                    <div class="px-3 py-1 bg-[#2563eb] text-white rounded-[10px] text-[13px] font-bold shadow-sm">{{ dashboardStats.regions.TW.total || 0 }}</div>
                </div>
                <div class="space-y-4">
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">指导文档</span>
                        <span class="text-[15px] font-[800] text-purple-600">{{ dashboardStats.regions.TW.GUIDANCE.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">事件报告</span>
                        <span class="text-[15px] font-[800] text-amber-500">{{ dashboardStats.regions.TW.EVENT.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">注册记录</span>
                        <span class="text-[15px] font-[800] text-emerald-500">{{ dashboardStats.regions.TW.REGISTRATION.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors py-1">
                        <span class="text-[13px] font-[600] text-slate-500">海关案例</span>
                        <span class="text-[15px] font-[800] text-teal-500">{{ dashboardStats.regions.TW.CUSTOMS.toLocaleString() }}</span>
                    </div>
                </div>
            </div>

            <!-- JP Card -->
            <div class="shrink-0 w-[280px] sm:w-[300px] bg-white/90 backdrop-blur-xl border border-white shadow-sm rounded-3xl p-6 transition-all hover:shadow-md hover:-translate-y-1 snap-start">
                <div class="flex justify-between items-center mb-6">
                    <h3 class="text-[15px] font-black text-slate-800 tracking-wide">日本 (JP)</h3>
                    <div class="px-3 py-1 bg-[#2563eb] text-white rounded-[10px] text-[13px] font-bold shadow-sm">{{ dashboardStats.regions.JP.total || 0 }}</div>
                </div>
                <div class="space-y-4">
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">指导文档</span>
                        <span class="text-[15px] font-[800] text-purple-600">{{ dashboardStats.regions.JP.GUIDANCE.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">召回记录</span>
                        <span class="text-[15px] font-[800] text-rose-500">{{ dashboardStats.regions.JP.RECALL.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors py-1">
                        <span class="text-[13px] font-[600] text-slate-500">注册记录</span>
                        <span class="text-[15px] font-[800] text-emerald-500">{{ dashboardStats.regions.JP.REGISTRATION.toLocaleString() }}</span>
                    </div>
                </div>
            </div>

            <!-- KR Card -->
            <div class="shrink-0 w-[280px] sm:w-[300px] bg-white/90 backdrop-blur-xl border border-white shadow-sm rounded-3xl p-6 transition-all hover:shadow-md hover:-translate-y-1 snap-start">
                <div class="flex justify-between items-center mb-6">
                    <h3 class="text-[15px] font-black text-slate-800 tracking-wide">韩国 (KR)</h3>
                    <div class="px-3 py-1 bg-[#2563eb] text-white rounded-[10px] text-[13px] font-bold shadow-sm">{{ dashboardStats.regions.KR.total || 0 }}</div>
                </div>
                <div class="space-y-4">
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">指导文档</span>
                        <span class="text-[15px] font-[800] text-purple-600">{{ dashboardStats.regions.KR.GUIDANCE.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">事件报告</span>
                        <span class="text-[15px] font-[800] text-amber-500">{{ dashboardStats.regions.KR.EVENT.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">召回记录</span>
                        <span class="text-[15px] font-[800] text-rose-500">{{ dashboardStats.regions.KR.RECALL.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center border-b border-slate-50 pb-3 hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors">
                        <span class="text-[13px] font-[600] text-slate-500">注册记录</span>
                        <span class="text-[15px] font-[800] text-emerald-500">{{ dashboardStats.regions.KR.REGISTRATION.toLocaleString() }}</span>
                    </div>
                    <div class="flex justify-between items-center hover:bg-slate-50/50 rounded-lg px-2 -mx-2 transition-colors py-1">
                        <span class="text-[13px] font-[600] text-slate-500">海关案例</span>
                        <span class="text-[15px] font-[800] text-teal-500">{{ dashboardStats.regions.KR.CUSTOMS.toLocaleString() }}</span>
                    </div>
                </div>
            </div>
            
        </div>

        <!-- ========================================== -->
        <!-- 2. AI JUDGEMENT CONTROLS                   -->
        <!-- ========================================== -->
        
        <!-- Main Content Area Container -->
        <div class="bg-white/80 backdrop-blur-xl border border-white/50 shadow-sm rounded-3xl p-6 relative transition-all hover:bg-white/90">
            
            <!-- Top Filters & Actions Bar (Unified Row) -->
            <div class="mb-8 border-b border-slate-100 pb-6">
                <!-- Flex Container for Everything -->
                <div class="flex flex-wrap items-end gap-x-6 gap-y-5 w-full">
                    
                    <!-- 1. Country Filter -->
                    <div class="flex flex-col gap-1.5 w-40 shrink-0">
                        <label class="text-[12px] font-bold text-slate-500 pl-1 tracking-wide">选择国家</label>
                        <div class="relative group">
                            <select 
                                v-model="selectedCountry"
                                class="w-full h-10 appearance-none bg-white border border-slate-200/80 text-slate-700 text-[13px] font-bold rounded-xl pl-4 pr-10 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all shadow-sm hover:border-slate-300 cursor-pointer"
                            >
                                <option value="ALL">全部国家</option>
                                <option value="US">US 美国</option>
                                <option value="EU">EU 欧盟</option>
                                <option value="JP">JP 日本</option>
                                <option value="CN">CN 中国</option>
                                <option value="KR">KR 韩国</option>
                                <option value="TW">TW 中国台湾</option>
                            </select>
                            <ChevronDownIcon class="w-4 h-4 absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none group-hover:text-indigo-500 transition-colors" />
                        </div>
                    </div>

                    <!-- 2. Risk Filter -->
                    <div class="flex flex-col gap-1.5 w-32 shrink-0">
                        <label class="text-[12px] font-bold text-slate-500 pl-1 tracking-wide">风险等级</label>
                        <div class="relative group">
                            <select 
                                v-model="selectedRiskLevel"
                                class="w-full h-10 appearance-none bg-white border border-slate-200/80 text-slate-700 text-[13px] font-bold rounded-xl pl-4 pr-10 outline-none focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 transition-all shadow-sm hover:border-slate-300 cursor-pointer"
                            >
                                <option value="ALL">全部等级</option>
                                <option value="HIGH">高风险</option>
                                <option value="MEDIUM">中风险</option>
                                <option value="LOW">低风险</option>
                            </select>
                            <ChevronDownIcon class="w-4 h-4 absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none group-hover:text-indigo-500 transition-colors" />
                        </div>
                    </div>

                    <!-- 3. Type Filter -->
                    <div class="flex flex-col gap-1.5 w-36 shrink-0">
                        <label class="text-[12px] font-bold text-slate-500 pl-1 tracking-wide">数据类型</label>
                        <div class="relative group">
                            <select 
                                v-model="selectedDataType"
                                class="w-full h-10 appearance-none bg-white border border-slate-200/80 text-slate-700 text-[14px] font-[500] rounded-xl pl-4 pr-10 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 transition-all shadow-sm hover:border-slate-300 cursor-pointer"
                            >
                                <option value="ALL">全部类型</option>
                                <option value="APPLICATION">申请记录</option>
                                <option value="REGISTRATION">注册记录</option>
                                <option value="RECALL">召回记录</option>
                                <option value="EVENT">事件报告</option>
                                <option value="GUIDANCE">指导文档</option>
                                <option value="CUSTOMS">海关案例</option>
                            </select>
                            <ChevronDownIcon class="w-4 h-4 absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none group-hover:text-blue-500 transition-colors" />
                        </div>
                    </div>

                    <!-- 4. Batch Size -->
                    <div class="flex flex-col gap-1.5 shrink-0 relative">
                        <label class="text-[12px] font-bold text-slate-500 pl-1 tracking-wide">判断数量 (批次)</label>
                        <div class="flex items-center gap-2 h-10">
                            <!-- Segmented Control -->
                            <div class="flex items-center bg-[#f4f5f7] p-[3px] rounded-full border border-slate-100 h-full w-[130px] shadow-inner">
                                <button @click="isAllData = false" :class="!isAllData ? 'bg-white shadow-sm text-indigo-600 font-[600]' : 'text-slate-500 hover:text-slate-700 font-[500]'" class="flex-1 h-full rounded-full text-[14px] transition-all tracking-wide">指定</button>
                                <button @click="isAllData = true" :class="isAllData ? 'bg-white shadow-sm text-indigo-600 font-[600]' : 'text-slate-500 hover:text-slate-700 font-[500]'" class="flex-1 h-full rounded-full text-[14px] transition-all tracking-wide">全部</button>
                            </div>
                            <!-- Inline Input -->
                            <input 
                                v-show="!isAllData"
                                v-model="batchQuantity" 
                                @input="handleQuantityInput"
                                type="number" 
                                min="1" max="100" placeholder="10" 
                                class="w-[72px] h-full text-center text-[15px] font-[500] text-slate-800 border border-slate-200/80 rounded-full focus:border-blue-500 focus:ring-1 focus:ring-blue-500 outline-none transition-all shadow-sm"
                                :class="{'border-rose-400 bg-rose-50/50 focus:border-rose-500 focus:ring-rose-500': quantityError}"
                            />
                        </div>
                        <p v-if="quantityError" class="text-rose-500 text-[11px] font-bold absolute -bottom-5 left-0 whitespace-nowrap">{{ quantityError }}</p>
                    </div>

                    <!-- Action Buttons -->
                    <div v-if="isAdmin" class="flex items-center gap-3 ml-auto shrink-0 h-10">
                        <button @click="exportAnalysisKeywords" class="h-full px-5 text-[13px] font-bold text-slate-500 hover:text-emerald-600 bg-white border border-slate-200 hover:border-emerald-200 hover:bg-emerald-50 rounded-xl transition-all shadow-sm">
                            导出关键词
                        </button>
                        <button @click="resetConfig" class="h-full px-5 text-[13px] font-bold text-slate-500 hover:text-rose-600 bg-white border border-slate-200 hover:border-rose-200 hover:bg-rose-50 rounded-xl transition-all shadow-sm">
                            还原默认配置
                        </button>
                        <button
                            @click="executeAI"
                            :disabled="isEstimatingAnalysis"
                            class="h-full px-6 text-[13px] font-bold text-white bg-indigo-600 hover:bg-indigo-700 disabled:bg-indigo-300 disabled:cursor-not-allowed border border-transparent rounded-xl transition-all shadow-md shadow-indigo-600/20 flex items-center justify-center group active:scale-95"
                        >
                            <LayoutGridIcon class="w-4 h-4 mr-2 opacity-80 group-hover:scale-110 transition-transform" :class="{ 'animate-pulse': isEstimatingAnalysis }" />
                            <span>{{ isEstimatingAnalysis ? '正在预估...' : '执行判断' }}</span>
                        </button>
                    </div>

                </div>
            </div>

            <div class="grid grid-cols-1 lg:grid-cols-2 gap-8">
                <!-- Blacklist Section -->
                <div class="p-1">
                    <div class="flex items-center gap-3 mb-4">
                        <div class="w-8 h-8 rounded-lg bg-slate-100 flex items-center justify-center text-slate-500 shadow-inner">
                            <ShieldAlertIcon class="w-4 h-4" />
                        </div>
                        <div>
                            <h3 class="font-bold text-slate-800 text-[15px]">黑名单关键词</h3>
                            <p class="text-xs text-slate-400 font-medium">匹配后直接设为低风险，跳过 AI 判断</p>
                        </div>
                    </div>

                    <div class="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm transition-all hover:shadow-md hover:border-slate-300">
                        <div v-if="isAdmin" class="p-2 border-b border-slate-100 bg-slate-50/50">
                            <!-- Add Blacklist Header -->
                            <div v-if="!isAddingBlacklist" @click="isAddingBlacklist = true" class="flex items-center gap-2 p-3 text-slate-500 hover:text-indigo-600 hover:bg-slate-100 rounded-xl cursor-pointer transition-all group">
                                <PlusIcon class="w-4 h-4 group-hover:scale-110 transition-transform" />
                                <span class="text-[14px] font-bold">添加黑名单关键词</span>
                            </div>
                            
                            <!-- Add Blacklist Input Area -->
                            <div v-else class="p-2 flex gap-2">
                                <input 
                                    ref="blacklistInput"
                                    v-model="newBlacklistKeyword" 
                                    @keyup.enter="confirmAddBlacklist"
                                    type="text" 
                                    placeholder="输入要屏蔽的企业名称（回车保存）..." 
                                    class="flex-1 bg-white border border-slate-200 rounded-xl px-4 py-2.5 outline-none focus:border-indigo-400 focus:ring-4 focus:ring-indigo-50 transition-all text-[14px] text-slate-700 font-medium placeholder:text-slate-300 placeholder:font-normal"
                                />
                                <button @click="confirmAddBlacklist" class="bg-indigo-600 text-white font-bold text-[13px] px-5 py-2 rounded-xl hover:bg-indigo-700 shadow-md shadow-indigo-500/20 active:scale-95 transition-all">保存</button>
                                <button @click="isAddingBlacklist = false; newBlacklistKeyword = ''" class="text-slate-500 font-medium hover:bg-slate-100 text-[13px] px-4 py-2 rounded-xl transition-all">取消</button>
                            </div>
                        </div>
                        
                        <!-- Fixed Height Container -->
                        <div class="h-[400px] relative bg-white flex flex-col">
                            <!-- Scrollable List Area -->
                            <div class="flex-1 overflow-y-auto custom-scrollbar">
                                <ul class="divide-y divide-slate-100" v-if="blacklist.length > 0">
                                    <li v-for="(item, index) in blacklist" :key="item.id" class="flex items-center justify-between p-4 hover:bg-slate-50/50 group transition-colors">
                                        <div class="flex items-center gap-4">
                                            <span class="w-6 h-6 rounded-full bg-slate-100 text-slate-400 text-xs font-bold flex items-center justify-center">{{ index + 1 }}</span>
                                            <span class="text-[14px] font-semibold text-slate-700 tracking-wide">{{ item.keyword }}</span>
                                        </div>
                                        <button v-if="isAdmin" @click="removeBlacklist(item.id, index)" class="text-slate-300 hover:text-rose-500 p-2 rounded-xl hover:bg-rose-50 transition-colors opacity-0 group-hover:opacity-100 focus:opacity-100">
                                            <Trash2Icon class="w-4 h-4" />
                                        </button>
                                    </li>
                                </ul>
                                
                                <!-- Empty State -->
                                <div v-else class="h-full flex flex-col items-center justify-center text-slate-400 py-12">
                                    <div class="w-16 h-16 bg-slate-50 rounded-full flex items-center justify-center mb-4">
                                        <DatabaseIcon class="w-6 h-6 text-slate-300" />
                                    </div>
                                    <p class="text-[14px] font-medium text-slate-400/80">暂无黑名单关键词</p>
                                </div>
                            </div>
                            
                            <!-- Info Alert Sticky at Bottom -->
                            <div class="m-4 bg-white border border-slate-200/80 shadow-sm rounded-xl p-4 flex gap-3 relative overflow-hidden group/alert mt-auto shrink-0 hidden md:flex">
                                <!-- Decorative bg -->
                                <div class="absolute -right-6 -bottom-6 w-24 h-24 bg-slate-50 rounded-full blur-xl group-hover/alert:bg-slate-100 transition-colors pointer-events-none"></div>
                                
                                <div class="shrink-0 mt-0.5 relative z-10">
                                    <ShieldAlertIcon class="w-5 h-5 text-slate-500" />
                                </div>
                                <div class="relative z-10">
                                    <h4 class="font-bold text-slate-800 text-[14px] mb-1">黑名单说明</h4>
                                    <p class="text-slate-500 text-[13px] leading-relaxed font-medium">匹配黑名单的记录将直接判定为低风险并拦截，无需消耗 AI 算力判定。常用于过滤已知完全不相关的常规公司。</p>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Whitelist Section -->
                <div class="p-1">
                    <div class="flex items-center justify-between mb-4">
                        <div class="flex items-center gap-3">
                            <div class="w-8 h-8 rounded-lg bg-emerald-50 flex items-center justify-center text-emerald-500 shadow-inner">
                                <ShieldCheckIcon class="w-4 h-4" />
                            </div>
                            <div>
                                <h3 class="font-bold text-slate-800 text-[15px]">白名单关键词</h3>
                                <p class="text-xs text-slate-400 font-medium">该名单中的制造商不加入黑名单</p>
                            </div>
                        </div>
                    </div>

                    <div class="bg-white border border-emerald-100 rounded-2xl overflow-hidden shadow-sm transition-all hover:shadow-md hover:border-emerald-300 flex flex-col">
                        <div v-if="isAdmin" class="p-2 border-b border-emerald-50 bg-emerald-50/30 flex items-center justify-between gap-2">
                            <!-- Add Whitelist Header -->
                            <div v-if="!isAddingWhitelist" @click="isAddingWhitelist = true" class="flex items-center gap-2 p-3 text-emerald-600 hover:bg-emerald-50 rounded-xl cursor-pointer transition-all group flex-1 min-w-0">
                                <PlusIcon class="w-4 h-4 group-hover:scale-110 transition-transform" />
                                <span class="text-[14px] font-bold">添加白名单关键词</span>
                            </div>
                            
                            <!-- Add Whitelist Input Area -->
                            <div v-else class="p-2 flex gap-2 w-full">
                                <input 
                                    ref="whitelistInput"
                                    v-model="newWhitelistKeyword" 
                                    @keyup.enter="confirmAddWhitelist"
                                    type="text" 
                                    placeholder="输入要保护的企业名称（回车保存）..." 
                                    class="flex-1 bg-white border border-emerald-200 rounded-xl px-4 py-2.5 outline-none focus:border-emerald-400 focus:ring-4 focus:ring-emerald-50 transition-all text-[14px] text-slate-700 font-medium placeholder:text-slate-300 placeholder:font-normal"
                                />
                                <button @click="confirmAddWhitelist" class="bg-emerald-500 text-white font-bold text-[13px] px-5 py-2 rounded-xl hover:bg-emerald-600 shadow-md shadow-emerald-500/20 active:scale-95 transition-all">保存</button>
                                <button @click="isAddingWhitelist = false; newWhitelistKeyword = ''" class="text-slate-500 font-medium hover:bg-slate-100 text-[13px] px-4 py-2 rounded-xl transition-all">取消</button>
                            </div>

                            <button
                                v-if="!isAddingWhitelist"
                                @click="rejudgeWhitelistData"
                                class="shrink-0 px-4 py-2.5 bg-white border border-emerald-200 text-emerald-600 text-[13px] font-bold rounded-xl hover:bg-emerald-50 hover:border-emerald-300 transition-all shadow-sm"
                            >
                                重新判断白名单数据
                            </button>
                        </div>
                        
                        <!-- Fixed Height Scrollable List -->
                        <div class="h-[400px] overflow-y-auto no-scrollbar relative bg-white flex flex-col">
                            <ul class="divide-y divide-emerald-100/80" v-if="whitelist.length > 0">
                                <li v-for="(item, index) in whitelist" :key="item.id" class="flex items-center justify-between p-4 hover:bg-emerald-50/30 group transition-colors">
                                    <div class="flex items-center gap-4">
                                        <span class="w-6 h-6 rounded-full bg-emerald-50 text-emerald-500 text-xs font-bold flex items-center justify-center">{{ index + 1 }}</span>
                                        <span class="text-[14px] font-semibold text-slate-700 tracking-wide">{{ item.keyword }}</span>
                                    </div>
                                    <button v-if="isAdmin" @click="removeWhitelist(item.id, index)" class="text-slate-300 hover:text-rose-500 p-2 rounded-xl hover:bg-rose-50 transition-colors opacity-0 group-hover:opacity-100 focus:opacity-100">
                                        <Trash2Icon class="w-4 h-4" />
                                    </button>
                                </li>
                            </ul>
                            
                            <!-- Empty State -->
                            <div v-else class="flex-1 flex flex-col items-center justify-center text-slate-400 py-12">
                                <div class="w-16 h-16 bg-emerald-50 rounded-full flex items-center justify-center mb-4">
                                    <DatabaseIcon class="w-6 h-6 text-emerald-200" />
                                </div>
                                <p class="text-[14px] font-medium text-emerald-600/60">暂无白名单关键词</p>
                            </div>
                            
                            <!-- Info Alert Sticky at Bottom -->
                            <div class="m-4 bg-white border border-emerald-100 shadow-sm rounded-xl p-4 flex gap-3 relative overflow-hidden group/alert mt-auto shrink-0 hidden md:flex">
                                <!-- Decorative bg -->
                                <div class="absolute -right-6 -bottom-6 w-24 h-24 bg-emerald-50 rounded-full blur-xl group-hover/alert:bg-emerald-100 transition-colors pointer-events-none"></div>
                                
                                <div class="shrink-0 mt-0.5 relative z-10">
                                    <CheckCircleIcon class="w-5 h-5 text-emerald-500" />
                                </div>
                                <div class="relative z-10">
                                    <h4 class="font-bold text-slate-800 text-[14px] mb-1">白名单说明</h4>
                                    <p class="text-slate-500 text-[13px] leading-relaxed font-medium">白名单制造商的产品将始终进行AI判断（即使匹配黑名单），且判断为不相关时也不会被加入黑名单。用于保护重要制造商免受误伤。</p>
                                </div>
                            </div>
                        </div>

                    </div>
                </div>
            </div>

        </div>

    </div>

    <!-- Category Details Tab View -->
    <div v-else class="flex-1 flex flex-col h-full overflow-hidden bg-slate-50/50">
        
        <!-- Action Bar & Stats -->
        <div class="px-4 lg:px-8 py-4 lg:py-5 border-b border-white/60 bg-white/40 backdrop-blur-md shrink-0">
            <div class="flex flex-wrap items-center justify-between gap-3">
                <div class="flex items-center gap-4 min-w-0">
                    <div class="w-9 h-9 lg:w-10 lg:h-10 bg-indigo-100 rounded-xl flex items-center justify-center text-indigo-600 shadow-inner shrink-0">
                        <DatabaseIcon class="w-4 h-4 lg:w-5 lg:h-5" />
                    </div>
                    <div class="min-w-0">
                        <h2 class="text-[15px] lg:text-[16px] font-black text-slate-800 tracking-tight">{{ activeTabName }} 数据库</h2>
                        <p class="text-slate-500 text-[11px] lg:text-[12px] font-medium mt-0.5">该分类下共收录 <span class="text-indigo-600 font-bold mx-0.5 tabular-nums inline-block min-w-[3ch] text-center">{{ categoryTotal.toLocaleString() }}</span> 条相关数据</p>
                    </div>
                </div>

                <button @click="fetchCategoryData" class="h-8 lg:h-9 px-3 lg:px-4 bg-white border border-slate-200 text-slate-600 text-[12px] lg:text-[13px] font-bold rounded-xl shadow-sm hover:shadow-md hover:text-indigo-600 hover:border-indigo-200 transition-all flex items-center gap-2 shrink-0">
                    <RefreshCwIcon class="w-3.5 h-3.5 lg:w-4 lg:h-4" :class="{'animate-spin text-indigo-500': isLoadingCategory}" />
                    刷新列表
                </button>
            </div>

            <!-- Sub-Category Pill Filters -->
            <div v-if="availableSubCategories.length > 0" class="mt-3 lg:mt-4 overflow-x-auto no-scrollbar">
                <div class="inline-flex items-center gap-2 bg-slate-100 border border-slate-200/80 p-1.5 rounded-2xl min-w-max">
                    <button 
                        v-for="subCat in availableSubCategories" 
                        :key="subCat.id"
                        @click="selectSubCategory(subCat.id)"
                        class="px-3.5 lg:px-4 py-1.5 rounded-[12px] text-[12px] lg:text-[13px] font-bold transition-all duration-200 whitespace-nowrap shrink-0"
                        :class="selectedSubCategory === subCat.id 
                            ? 'bg-white text-indigo-600 shadow-sm border border-slate-200/60 ring-1 ring-slate-900/5' 
                            : 'bg-transparent text-slate-500 hover:text-slate-700 hover:bg-slate-200/50 border border-transparent'"
                    >
                        {{ subCat.name }}
                    </button>
                </div>
            </div>
        </div>

        <!-- Data Source Info Banner (contextual) -->
        <div v-if="dataSourceInfo" class="mx-4 lg:mx-8 mt-4 bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-100/80 rounded-2xl p-4 flex items-start gap-3 shadow-sm">
            <div class="shrink-0 mt-0.5">
                <InfoIcon class="w-4 h-4 text-blue-500" />
            </div>
            <div class="text-[12.5px] text-slate-600 leading-relaxed">
                <span class="font-bold text-slate-700">{{ dataSourceInfo.label }}</span>
                <span class="mx-1.5 text-slate-300">|</span>
                {{ dataSourceInfo.desc }}
                <a :href="dataSourceInfo.url" target="_blank" class="ml-1 text-indigo-500 hover:text-indigo-700 font-bold underline underline-offset-2 decoration-indigo-300 hover:decoration-indigo-500 transition-colors">{{ dataSourceInfo.urlLabel }} ↗</a>
            </div>
        </div>

        <!-- Table Container -->
        <div class="flex-1 overflow-auto p-4 lg:p-6 relative">
            <div v-if="isLoadingCategory" class="absolute inset-0 z-10 bg-white/50 backdrop-blur-sm flex items-center justify-center">
                <div class="w-12 h-12 border-4 border-indigo-200 border-t-indigo-600 rounded-full animate-spin"></div>
            </div>
            
            <div class="bg-white border border-slate-100 rounded-2xl shadow-sm overflow-hidden min-h-[400px]">
                <div class="overflow-x-auto">
                <table class="min-w-[920px] w-full text-left border-collapse">
                    <thead class="bg-slate-50/80">
                        <tr class="text-left text-slate-400 font-black whitespace-nowrap text-[13px]">
                            <th class="px-5 py-4 w-[100px] whitespace-nowrap">风险等级</th>
                            <th class="px-5 py-4 w-[320px]">事件标题</th>
                            <th class="px-5 py-4 w-[120px] whitespace-nowrap">发布时间</th>
                            <th class="px-5 py-4 min-w-[360px]">内容摘要</th>
                            <th class="px-5 py-4 w-[150px] text-right whitespace-nowrap">操作</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr v-for="item in categoryItems" :key="item.id" class="border-t border-slate-100 hover:bg-indigo-50/30 transition-colors group">
                            <td class="px-5 py-4 align-top whitespace-nowrap">
                                <span class="inline-flex whitespace-nowrap rounded-full px-3 py-1 text-xs font-black border"
                                    :class="{
                                        'bg-rose-100 text-rose-600 border-rose-200': item.risk_level === 'HIGH',
                                        'bg-amber-100 text-amber-600 border-amber-200': item.risk_level === 'MEDIUM',
                                        'bg-emerald-100 text-emerald-600 border-emerald-200': item.risk_level === 'LOW' || !item.risk_level,
                                    }">
                                    {{ item.risk_level === 'HIGH' ? '高风险' : (item.risk_level === 'MEDIUM' ? '中风险' : '低风险') }}
                                </span>
                            </td>
                            <td class="px-5 py-4 align-top">
                                <div class="font-black text-slate-800 leading-snug break-words" :title="item.title">{{ item.title || '无标题记录' }}</div>
                                <div class="mt-2.5 flex flex-wrap gap-2">
                                    <span class="inline-flex whitespace-nowrap rounded-full bg-indigo-50 px-3 py-1 text-[11px] font-bold text-indigo-600 border border-indigo-100" :title="item.source_agency || '未知来源'">
                                        {{ formatSourceLabel(item.source_agency) }}
                                    </span>
                                    <span v-if="item.confidence !== null && item.confidence !== undefined" class="inline-flex whitespace-nowrap rounded-full bg-slate-50 px-3 py-1 text-[11px] font-bold text-slate-500 border border-slate-100">
                                        置信度 {{ formatConfidence(item.confidence) }}
                                    </span>
                                </div>
                            </td>
                            <td class="px-5 py-4 align-top">
                                <span class="text-[13px] font-bold text-slate-500 whitespace-nowrap">{{ formatPublishDate(item) }}</span>
                            </td>
                            <td class="px-5 py-4 align-top">
                                <div class="text-slate-500 leading-relaxed text-[13px] line-clamp-3 break-words max-w-[500px]" :title="getItemSubtitle(item)">{{ getItemSubtitle(item) }}</div>
                            </td>
                            <td class="px-5 py-4 align-top whitespace-nowrap">
                                <div class="flex items-center justify-end gap-2">
                                    <button
                                        @click="openDetailModal(item)"
                                        class="whitespace-nowrap rounded-2xl border border-slate-200 bg-white px-4 py-2 text-xs font-bold text-slate-600 hover:border-indigo-200 hover:text-indigo-600 transition-colors"
                                    >
                                        查看详情
                                    </button>
                                    <a :href="item.source_url" target="_blank" v-if="item.source_url" class="whitespace-nowrap flex items-center justify-center rounded-2xl bg-indigo-50 border border-indigo-100 px-4 py-2 text-xs font-bold text-indigo-600 hover:bg-indigo-100 transition-colors">
                                        来源链接
                                    </a>
                                </div>
                            </td>
                        </tr>
                        
                        <tr v-if="categoryItems.length === 0 && !isLoadingCategory">
                            <td colspan="5" class="py-20 text-center">
                                <div class="flex flex-col items-center justify-center">
                                    <div class="w-16 h-16 bg-slate-50 rounded-full flex items-center justify-center mb-4 border border-slate-100">
                                        <DatabaseIcon class="w-6 h-6 text-slate-300" />
                                    </div>
                                    <p class="text-[15px] font-bold text-slate-500 mb-1">未找到相关数据</p>
                                    <p class="text-[13px] font-medium text-slate-400">目前选中的分类下没有监控到相关记录</p>
                                </div>
                            </td>
                        </tr>
                    </tbody>
                </table>
                </div>
            </div>
            
            <!-- Pagination Controls -->
            <div class="mt-6 flex items-center justify-between px-2 pb-6" v-if="categoryTotal > 0">
                <span class="text-[13px] font-semibold text-slate-500">
                    显示 {{ ((categoryPage - 1) * categoryPageSize) + 1 }} - {{ Math.min(categoryPage * categoryPageSize, categoryTotal) }} 条，共 <span class="text-slate-800 font-bold bg-white px-2 py-0.5 rounded-md border border-slate-200 mx-1">{{ categoryTotal }}</span> 条记录
                </span>
                
                <div class="flex items-center gap-2">
                    <button 
                        @click="changeCategoryPage(-1)" 
                        :disabled="categoryPage === 1 || isLoadingCategory"
                        class="px-4 py-2 bg-white border border-slate-200 text-slate-600 text-[13px] font-bold rounded-xl hover:bg-slate-50 hover:text-indigo-600 disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:text-slate-600 disabled:hover:bg-white shadow-sm transition-all shadow-slate-200/50"
                    >
                        上一页
                    </button>
                    
                    <span class="text-[14px] font-black text-indigo-600 px-4">
                        第 {{ categoryPage }} 页 
                        <span class="text-slate-400 font-medium text-[12px] mx-1">/</span> 
                        <span class="text-slate-500 font-semibold">{{ Math.ceil(categoryTotal / categoryPageSize) || 1 }}</span>
                    </span>
                    
                    <button 
                        @click="changeCategoryPage(1)"
                        :disabled="categoryPage >= Math.ceil(categoryTotal / categoryPageSize) || isLoadingCategory"
                        class="px-4 py-2 bg-white border border-slate-200 text-slate-600 text-[13px] font-bold rounded-xl hover:bg-slate-50 hover:text-indigo-600 disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:text-slate-600 disabled:hover:bg-white shadow-sm transition-all shadow-slate-200/50"
                    >
                        下一页
                    </button>
                </div>
            </div>
            
        </div>
    </div>

    <Teleport to="body">
        <!-- Custom Confirm Modal -->
        <div v-if="showConfirmModal" class="fixed inset-0 z-[1000] flex items-center justify-center bg-slate-900/45 backdrop-blur-sm transition-all p-4">
            <div class="bg-white/95 backdrop-blur-xl border border-white rounded-3xl p-6 max-w-md w-full shadow-2xl transform scale-100 transition-all">
                <div class="flex items-center gap-3 mb-4">
                    <div class="w-10 h-10 rounded-xl bg-amber-100 text-amber-600 flex items-center justify-center shadow-inner">
                        <ShieldAlertIcon class="w-5 h-5" />
                    </div>
                    <h3 class="text-lg font-bold text-slate-800">确认操作</h3>
                </div>
                <p class="text-slate-600 text-[14px] font-medium mb-8 leading-relaxed whitespace-pre-line">{{ confirmMessage }}</p>
                <div class="flex gap-3 justify-end">
                    <button @click="closeConfirmModal" class="px-5 py-2.5 rounded-xl text-[13px] font-bold text-slate-500 hover:bg-slate-100 transition-colors">取消</button>
                    <button @click="executeConfirmAction" class="px-5 py-2.5 rounded-xl text-[13px] font-bold bg-indigo-600 text-white shadow-md shadow-indigo-500/30 hover:bg-indigo-700 hover:-translate-y-0.5 transition-all">确定执行</button>
                </div>
            </div>
        </div>

        <!-- Custom Alert Modal -->
        <div v-if="showAlertModal" class="fixed inset-0 z-[1000] flex items-center justify-center bg-slate-900/45 backdrop-blur-sm transition-all p-4">
            <div class="bg-white/95 backdrop-blur-xl border border-white rounded-3xl p-8 max-w-md w-full shadow-2xl transform scale-100 transition-all text-center relative overflow-hidden group">
                <div class="absolute -right-10 -top-10 w-40 h-40 bg-indigo-50 rounded-full blur-3xl opacity-50 pointer-events-none"></div>
                
                <div class="w-16 h-16 rounded-2xl bg-slate-50 flex items-center justify-center mx-auto mb-5 shadow-inner relative z-10"
                     :class="{'text-emerald-500': alertType === 'success', 'text-rose-500': alertType === 'error', 'text-indigo-500': alertType === 'info'}">
                    <CheckCircleIcon v-if="alertType === 'success'" class="w-8 h-8" />
                    <XIcon v-else-if="alertType === 'error'" class="w-8 h-8" />
                    <DatabaseIcon v-else class="w-8 h-8" />
                </div>
                <h3 class="text-lg font-black text-slate-800 mb-2 relative z-10 tracking-tight">{{ alertTitle }}</h3>
                <p class="text-slate-500 text-[13.5px] font-medium mb-8 leading-loose whitespace-pre-line relative z-10">{{ alertMessage }}</p>
                <button @click="showAlertModal = false" class="w-full px-5 py-3 rounded-xl text-[14px] font-bold text-white shadow-lg transition-all hover:-translate-y-0.5 relative z-10"
                        :class="{'bg-emerald-500 shadow-emerald-500/30 hover:bg-emerald-600': alertType === 'success', 'bg-rose-500 shadow-rose-500/30 hover:bg-rose-600': alertType === 'error', 'bg-indigo-600 shadow-indigo-500/30 hover:bg-indigo-700': alertType === 'info'}">
                    我知道了
                </button>
            </div>
        </div>

        <HighRiskDetailModal
            :open="showDetailModal"
            :item="detailItem"
            variant="analysis"
            :show-edit="false"
            @close="closeDetailModal"
        />
    </Teleport>

  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { createReconnectableWebSocket } from '../../utils/websocket'
import { formatSourceLabel } from '../../utils/sourceLabels'
import { isAdmin } from '../../utils/auth'
import { PlusIcon, Trash2Icon, XIcon, CheckCircleIcon, PlayIcon, RefreshCwIcon, DatabaseIcon, LayoutGridIcon, ChevronDownIcon, ShieldAlertIcon, ShieldCheckIcon, InfoIcon, AlertTriangleIcon, FlaskConicalIcon, BellIcon, FileCheckIcon, BookOpenIcon, GlobeIcon } from 'lucide-vue-next'
import HighRiskDetailModal from '../../components/HighRiskDetailModal.vue'

const API_BASE = "/api"

const showAlertBanner = ref(true)

// Custom Modal State
const showConfirmModal = ref(false)
const confirmMessage = ref('')
let pendingConfirmAction = null

const openConfirm = (msg, action) => {
    confirmMessage.value = msg
    pendingConfirmAction = action
    showConfirmModal.value = true
}

const closeConfirmModal = () => {
    showConfirmModal.value = false
    pendingConfirmAction = null
}

const executeConfirmAction = () => {
    if (pendingConfirmAction) pendingConfirmAction()
    showConfirmModal.value = false
}

const showAlertModal = ref(false)
const alertMessage = ref('')
const alertTitle = ref('')
const alertType = ref('info') // 'success', 'error', 'info'

const customAlert = (title, msg, type = 'info') => {
    alertTitle.value = title
    alertMessage.value = msg
    alertType.value = type
    showAlertModal.value = true
}

const analysisProgress = ref({ current: 0, total: 0 })
const isEstimatingAnalysis = ref(false)
const analysisStatus = ref({
    visible: false,
    type: 'running',
    title: '',
    message: '',
})

const setAnalysisStatus = (type, title, message) => {
    analysisStatus.value = {
        visible: true,
        type,
        title,
        message,
    }
}

const activeTab = ref('ai_judgement')
const tabs = [
    { id: 'ai_judgement', name: '智能AI判断' },
    { id: 'recall', name: '召回记录' },
    { id: 'application', name: '申请记录' },
    { id: 'event', name: '事件报告' },
    { id: 'registration', name: '注册记录' },
    { id: 'guidance', name: '指导文档' },
    { id: 'customs', name: '海关案例' }
]

const activeTabName = computed(() => {
    return tabs.find(t => t.id === activeTab.value)?.name || ''
})

// Sub Category Definitions
const subCategoryMap = {
    'recall': [
        { id: 'ALL', name: '全部召回记录' },
        { id: 'US_FDA_RECALL', name: '美国 FDA' },
        { id: 'EU_RECALL', name: '欧盟 Safety Gate' },
        { id: 'JP_PMDA_RECALL', name: '日本 PMDA' },
        { id: 'KR_MFDS_RECALL', name: '韩国 MFDS' },
        { id: 'TW_TFDA_RECALL', name: '台湾 TFDA' },
    ],
    'application': [
        { id: 'ALL', name: '全部申请记录' },
        { id: 'US_FDA_510K', name: '美国 FDA 510(k)' },
    ],
    'event': [
        { id: 'ALL', name: '全部事件报告' },
        { id: 'US_FDA_EVENT', name: '美国 FDA' },
        { id: 'TW_TFDA_EVENT', name: '台湾 TFDA' },
    ],
    'registration': [
        { id: 'ALL', name: '全部注册记录' },
        { id: 'US_FDA_REGISTRATION', name: '美国 FDA' },
        { id: 'EU_EUDAMED', name: '欧盟 EUDAMED' },
        { id: 'EU_MANUFACTURERS', name: '欧盟 Manufacturers' },
        { id: 'CN_NMPA', name: '中国 NMPA' },
        { id: 'JP_PMDA_REGISTRATION', name: '日本 PMDA' },
        { id: 'KR_MFDS_REGISTRATION', name: '韩国 MFDS' },
        { id: 'TW_TFDA_REGISTRATION', name: '台湾 TFDA' },
    ],
    'guidance': [
        { id: 'ALL', name: '全部指导文档' },
        { id: 'US_FDA_GUIDANCE', name: '美国 FDA' },
        { id: 'EU_GUIDANCE', name: '欧盟 MDCG' },
        { id: 'JP_PMDA_GUIDANCE', name: '日本 PMDA' },
        { id: 'KR_MFDS_GUIDANCE', name: '韩国 MFDS' },
        { id: 'TW_TFDA_GUIDANCE', name: '台湾 TFDA' },
    ],
    'customs': [
        { id: 'ALL', name: '全部海关数据' },
        { id: 'US_CBP', name: '美国 CBP 简报' },
        { id: 'US_CBP_RULINGS', name: '美国 CBP 裁决' },
        { id: 'EU_EBTI_CUSTOMS', name: '欧盟 EBTI' },
        { id: 'EU_CUSTOMS_CASE', name: '欧盟海关 (CLASS)' },
        { id: 'KR_CUSTOMS_CASE', name: '韩国海关' },
        { id: 'TW_CUSTOMS_CASE', name: '台湾海关' },
    ]
}

const selectedSubCategory = ref('ALL')

const availableSubCategories = computed(() => {
    return subCategoryMap[activeTab.value] || []
})

// Data source info for specific sub-categories
const dataSourceInfoMap = {
    'US_FDA_REGISTRATION': {
        label: '数据来源：openFDA API',
        desc: '该数据通过 openFDA 器械注册 API 采集，FDA 官网不支持注册记录的直接链接。操作列的链接将打开该条目的 API 原始数据。手动查询请访问',
        url: 'https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfRL/rl.cfm',
        urlLabel: 'FDA 器械注册查询系统'
    },
    'US_FDA_EVENT': {
        label: '数据来源：openFDA API',
        desc: '该数据通过 openFDA 不良事件 API 采集。操作列链接将打开 MAUDE 数据库的报告详情。手动查询请访问',
        url: 'https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfMAUDE/search.CFM',
        urlLabel: 'FDA MAUDE 数据库'
    },
    'US_FDA_510K': {
        label: '数据来源：openFDA API',
        desc: '该数据通过 openFDA 510(k) API 采集。操作列链接将打开 FDA 官方的 510(k) 提交详情页。手动查询请访问',
        url: 'https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/pmn.cfm',
        urlLabel: 'FDA 510(k) 数据库'
    },
    'US_FDA_RECALL': {
        label: '数据来源：openFDA API',
        desc: '该数据通过 openFDA 器械召回 API 采集。操作列链接将打开 FDA 官方的召回详情页。手动查询请访问',
        url: 'https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfRES/res.cfm',
        urlLabel: 'FDA 召回数据库'
    },
    'US_FDA_GUIDANCE': {
        label: '数据来源：FDA 官网',
        desc: '该数据从 FDA 指导文档页面直接爬取，操作列链接可打开原始文档页面。手动浏览请访问',
        url: 'https://www.fda.gov/medical-devices/device-advice-comprehensive-regulatory-assistance/guidance-documents-medical-devices-and-radiation-emitting-products',
        urlLabel: 'FDA 指导文档列表'
    },
    'US_CBP': {
        label: '数据来源：CBP 官网',
        desc: '该数据从美国海关与边境保护局 (CBP) 公告页面直接爬取，操作列链接可打开原始公告页面。手动浏览请访问',
        url: 'https://www.cbp.gov/trade/rulings/bulletin-decisions',
        urlLabel: 'CBP 公告决定'
    },
    'US_CBP_RULINGS': {
        label: '数据来源：CBP 裁决系统 API',
        desc: '该数据通过 CBP 裁决搜索 API 采集，操作列链接可打开裁决详情页。手动查询请访问',
        url: 'https://rulings.cbp.gov/home',
        urlLabel: 'CBP 裁决搜索系统'
    },
    'EU_RECALL': {
        label: '数据来源：EU Safety Gate API',
        desc: '该数据通过欧盟 Safety Gate 官方公开接口采集，覆盖最新危险产品通报。操作列链接可打开 Safety Gate 详情页。手动查询请访问',
        url: 'https://ec.europa.eu/safety-gate-alerts/screen/search',
        urlLabel: 'EU Safety Gate 查询页'
    },
    'JP_PMDA_RECALL': {
        label: '数据来源：PMDA 医疗器械安全信息页',
        desc: '该数据从日本 PMDA 医疗器械召回与安全信息页面直接采集，操作列链接可打开原始公告或详情页。手动查询请访问',
        url: 'https://www.pmda.go.jp/safety/info-services/devices/medical-safety-information/0001.html',
        urlLabel: 'PMDA 安全信息列表'
    },
    'KR_MFDS_RECALL': {
        label: '数据来源：韩国 MFDS 医疗器械回收公告',
        desc: '该数据从韩国 MFDS 医疗器械回收公告页面采集，覆盖已发布的器械回收与安全处置通知。操作列链接可打开原始公告页面。手动查询请访问',
        url: 'https://nedrug.mfds.go.kr/pbp/CCBBB01/getItem?totalPages=1&limit=10&sort=&sortOrder=&searchYn=true&page=1',
        urlLabel: 'MFDS 回收公告入口'
    },
    'TW_TFDA_RECALL': {
        label: '数据来源：台湾 TFDA 安全及品质警讯',
        desc: '该数据从台湾 TFDA 医疗器材安全及品质警讯页面直接采集，覆盖器械回收与安全警讯通知。操作列链接可打开原始公告详情页。手动查询请访问',
        url: 'https://www.fda.gov.tw/TC/siteList.aspx?sid=4275',
        urlLabel: 'TFDA 安全及品质警讯'
    },
    'TW_TFDA_EVENT': {
        label: '数据来源：台湾 TFDA 通报与安全监视专区',
        desc: '该数据从台湾 TFDA 医疗器材「通报相关表单」栏目采集，主要展示不良事件、严重不良事件与通报作业相关文件。操作列链接可打开原始文档或下载页。手动查询请访问',
        url: 'https://www.fda.gov.tw/TC/siteList.aspx?sid=4273',
        urlLabel: 'TFDA 通报相关表单'
    },
    'EU_EUDAMED': {
        label: '数据来源：EUDAMED UDI-DI API',
        desc: '该数据通过欧盟 EUDAMED 设备公开接口采集，主要用于展示器械基础登记信息。操作列链接可打开对应原始查询页面。手动查询请访问',
        url: 'https://ec.europa.eu/tools/eudamed',
        urlLabel: 'EUDAMED 门户'
    },
    'EU_MANUFACTURERS': {
        label: '数据来源：EUDAMED Economic Operators API',
        desc: '该数据通过 EUDAMED 经济运营者接口采集，包含 SRN 与基础主体信息。操作列链接可打开该 SRN 的原始接口查询。手动查询请访问',
        url: 'https://ec.europa.eu/tools/eudamed/#/screen/search-eo',
        urlLabel: 'EUDAMED 运营者查询'
    },
    'EU_EUDAMED_MANUFACTURERS': {
        label: '数据来源：EUDAMED Economic Operators API',
        desc: '该数据通过 EUDAMED 经济运营者接口采集，包含 SRN 与基础主体信息。操作列链接可打开该 SRN 的原始接口查询。手动查询请访问',
        url: 'https://ec.europa.eu/tools/eudamed/#/screen/search-eo',
        urlLabel: 'EUDAMED 运营者查询'
    },
    'EU_GUIDANCE': {
        label: '数据来源：欧盟 MDCG 指导文档页',
        desc: '该数据从欧盟医疗器械法规指导页面直接采集，覆盖 MDCG 指导文件与附录。操作列链接可打开原始文档页面。手动浏览请访问',
        url: 'https://health.ec.europa.eu/medical-devices-sector/new-regulations/guidance-mdcg-endorsed-documents-and-other-guidance_en',
        urlLabel: 'MDCG Guidance 列表'
    },
    'EU_EBTI_CUSTOMS': {
        label: '数据来源：欧盟 EBTI 检索系统',
        desc: '该数据通过欧盟 EBTI（约束性关税信息）检索页面采集，操作列链接可打开原始裁定详情页。手动查询请访问',
        url: 'https://ec.europa.eu/taxation_customs/dds2/ebti/ebti_consultation.jsp?Lang=en',
        urlLabel: 'EU EBTI 查询系统'
    },
    'EU_EBTI': {
        label: '数据来源：欧盟 EBTI 检索系统',
        desc: '该数据通过欧盟 EBTI（约束性关税信息）检索页面采集，操作列链接可打开原始裁定详情页。手动查询请访问',
        url: 'https://ec.europa.eu/taxation_customs/dds2/ebti/ebti_consultation.jsp?Lang=en',
        urlLabel: 'EU EBTI 查询系统'
    },
    'EU_CUSTOMS_CASE': {
        label: '数据来源：EU CLASS 公共接口',
        desc: '该数据通过欧盟 CLASS（税则归类信息）公开接口采集，操作列链接可打开原始文档或案例来源。手动查询请访问',
        url: 'https://webgate.ec.europa.eu/class-public-ui-web/#/search',
        urlLabel: 'EU CLASS 查询页'
    },
    'CN_NMPA': {
        label: '数据来源：NMPA 数据查询平台',
        desc: '该数据通过 NMPA 医疗器械检索接口采集。由于 NMPA 单条详情直链存在会话与防护限制，操作列将打开官方搜索结果页（已定位到对应数据库）。如需快速定位，请使用标题中的注册证编号在页面搜索框查询。',
        url: 'https://www.nmpa.gov.cn/datasearch/home-index.html#category=ylqx',
        urlLabel: 'NMPA 医疗器械查询入口'
    },
    'JP_PMDA_REGISTRATION': {
        label: '数据来源：PMDA Approved Information',
        desc: '该数据从日本 PMDA 医疗器械审评与核准信息页面采集，主要展示器械审评报告与获批信息。操作列链接可打开原始详情页。手动查询请访问',
        url: 'https://www.pmda.go.jp/english/review-services/reviews/approved-information/devices/0001.html',
        urlLabel: 'PMDA Approved Information'
    },
    'KR_MFDS_REGISTRATION': {
        label: '数据来源：韩国 MFDS e-Medi 查询系统',
        desc: '该数据从韩国 MFDS e-Medi 医疗器械产品检索页采集，展示注册证与基础产品信息。操作列链接可打开官方原始查询页面。手动查询请访问',
        url: 'https://emedi.mfds.go.kr/#!CECAB01F010',
        urlLabel: 'MFDS e-Medi 查询系统'
    },
    'TW_TFDA_REGISTRATION': {
        label: '数据来源：台湾 TFDA 医疗器材许可证查询',
        desc: '该数据从台湾 TFDA 医疗器材许可证公开检索页采集，主要展示注册证、产品名称与持证信息。操作列链接可打开原始详情页。手动查询请访问',
        url: 'https://info.fda.gov.tw/mlms/H0001.aspx',
        urlLabel: 'TFDA 医疗器材许可证查询'
    },
    'JP_PMDA_GUIDANCE': {
        label: '数据来源：PMDA 通知与指导页面',
        desc: '该数据从日本 PMDA 医疗器械指导与通知页面直接采集，覆盖通知、问答与指导性文件。操作列链接可打开原始文档页面。手动查询请访问',
        url: 'https://www.pmda.go.jp/english/review-services/reviews/0001.html',
        urlLabel: 'PMDA Guidance 列表'
    },
    'KR_MFDS_GUIDANCE': {
        label: '数据来源：韩国 MFDS 指导文档页',
        desc: '该数据从韩国 MFDS 医疗器械指导文档与法规通知页面采集，操作列链接可打开原始文档页面。手动查询请访问',
        url: 'https://www.mfds.go.kr/brd/m_218/list.do',
        urlLabel: 'MFDS 指导文档列表'
    },
    'TW_TFDA_GUIDANCE': {
        label: '数据来源：台湾 TFDA 法规与指导专区',
        desc: '该数据从台湾 TFDA 医疗器材法规、行政规定与指导页面采集，覆盖法规、管理办法与指导通知。操作列链接可打开原始文档详情页。手动查询请访问',
        url: 'https://www.fda.gov.tw/TC/siteList.aspx?sid=11652&scid=794',
        urlLabel: 'TFDA 法规指导专区'
    },
    'KR_CUSTOMS_CASE': {
        label: '数据来源：韩国关税厅 CLIP 关税法令信息门户',
        desc: '该数据从韩国关税厅 CLIP 门户的归类案例检索页面采集，操作列链接可打开原始案例或门户查询页。手动查询请访问',
        url: 'https://unipass.customs.go.kr/clip/prlstclsfsrch/openULS0203042S.do',
        urlLabel: '韩国海关归类案例查询'
    },
    'TW_CUSTOMS_CASE': {
        label: '数据来源：台湾关务署税则预先审查案例',
        desc: '该数据从台湾关务署税则预先审查案例页面采集，主要展示税则分类案例与裁定摘要。操作列链接可打开原始案例详情页。手动查询请访问',
        url: 'https://web.customs.gov.tw/News_Content.aspx?n=AF796F3E2E6651D0&s=9B5AC08D1A5B19A7',
        urlLabel: '台湾海关案例查询'
    }
}

const dataSourceInfo = computed(() => {
    return dataSourceInfoMap[selectedSubCategory.value] || null
})

const formatPublishDate = (item) => {
    const raw = item?.publish_date || item?.crawled_at
    if (!raw) return '未知时间'
    return String(raw).split('T')[0]
}

const formatConfidence = (value) => {
    const num = Number(value)
    if (Number.isNaN(num)) return '--'
    return num.toFixed(2)
}

const getItemSubtitle = (item) => {
    const reason = String(item?.analysis_reason || '').trim()
    if (reason) return reason
    const summary = String(item?.description || item?.remark || item?.content || item?.summary || '').trim()
    return summary || '暂无摘要'
}

const selectSubCategory = (subId) => {
    selectedSubCategory.value = subId;
    categoryPage.value = 1;
    fetchCategoryData();
}

watch(activeTab, (newTab) => {
    selectedSubCategory.value = 'ALL';
    if (newTab !== 'ai_judgement') {
        categoryPage.value = 1;
        fetchCategoryData();
    }
})

// Batch Quantity Logic
const isAllData = ref(false)
const batchQuantity = ref(10)
const quantityError = ref('')

// Filter State
const selectedCountry = ref('ALL')
const selectedRiskLevel = ref('ALL')
const selectedDataType = ref('ALL')

const handleQuantityInput = () => {
    if (batchQuantity.value > 100) {
        batchQuantity.value = 100
        quantityError.value = '为了防止过载，单次最多允许执行 100 个批次'
        setTimeout(() => quantityError.value = '', 3000)
    } else if (batchQuantity.value < 1 && batchQuantity.value !== '') {
        batchQuantity.value = 1
    } else {
        quantityError.value = ''
    }
}

// Lists State
const isAddingBlacklist = ref(false)
const newBlacklistKeyword = ref('')
const blacklistInput = ref(null)

const isAddingWhitelist = ref(false)
const newWhitelistKeyword = ref('')
const whitelistInput = ref(null)

const blacklist = ref([])
const whitelist = ref([])

const categoryItems = ref([])
const categoryTotal = ref(0)
const categoryPage = ref(1)
const categoryPageSize = ref(10)
const isLoadingCategory = ref(false)
const showDetailModal = ref(false)
const detailItem = ref(null)

const fetchCategoryData = async () => {
    if (activeTab.value === 'ai_judgement') return;
    
    isLoadingCategory.value = true;
    try {
        const payload = {
            category: activeTab.value.toUpperCase(),
            page: categoryPage.value,
            page_size: categoryPageSize.value
        };

        if (selectedSubCategory.value !== 'ALL') {
             payload.sub_category = selectedSubCategory.value;
        }

        const res = await fetch(`${API_BASE}/news/search`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        if (res.ok) {
            const data = await res.json();
            categoryItems.value = data.items || [];
            categoryTotal.value = data.total || 0;
        }
    } catch (err) {
        console.error("Failed to load category data:", err);
    } finally {
        isLoadingCategory.value = false;
    }
}

const changeCategoryPage = (delta) => {
    const newPage = categoryPage.value + delta;
    if (newPage >= 1 && newPage <= Math.ceil(categoryTotal.value / categoryPageSize.value)) {
        categoryPage.value = newPage;
        fetchCategoryData();
    }
}

const openDetailModal = (item) => {
    detailItem.value = item
    showDetailModal.value = true
}

const closeDetailModal = () => {
    showDetailModal.value = false
    detailItem.value = null
}

// New Comprehensive Stats
const dashboardStats = ref({
  overview: {
    RECALL: { total: 0, HIGH: 0, MEDIUM: 0, LOW: 0 },
    APPLICATION: { total: 0, HIGH: 0, MEDIUM: 0, LOW: 0 },
    EVENT: { total: 0, HIGH: 0, MEDIUM: 0, LOW: 0 },
    REGISTRATION: { total: 0, HIGH: 0, MEDIUM: 0, LOW: 0 },
    GUIDANCE: { total: 0, HIGH: 0, MEDIUM: 0, LOW: 0 },
    CUSTOMS: { total: 0, HIGH: 0, MEDIUM: 0, LOW: 0 }
  },
  regions: {
    US: { total: 0, GUIDANCE: 0, RECALL: 0, REGISTRATION: 0, CUSTOMS: 0, EVENT: 0, APPLICATION: 0 },
    CN: { total: 0, GUIDANCE: 0, RECALL: 0, REGISTRATION: 0, CUSTOMS: 0, EVENT: 0, APPLICATION: 0 },
    EU: { total: 0, GUIDANCE: 0, RECALL: 0, REGISTRATION: 0, CUSTOMS: 0, EVENT: 0, APPLICATION: 0 },
    TW: { total: 0, GUIDANCE: 0, RECALL: 0, REGISTRATION: 0, CUSTOMS: 0, EVENT: 0, APPLICATION: 0 },
    JP: { total: 0, GUIDANCE: 0, RECALL: 0, REGISTRATION: 0, CUSTOMS: 0, EVENT: 0, APPLICATION: 0 },
    KR: { total: 0, GUIDANCE: 0, RECALL: 0, REGISTRATION: 0, CUSTOMS: 0, EVENT: 0, APPLICATION: 0 }
  }
})

const fetchComprehensiveStats = async () => {
    try {
        const response = await fetch(`${API_BASE}/dashboard/comprehensive_stats`)
        if (response.ok) {
            const data = await response.json()
            if (data.overview && data.regions) {
                dashboardStats.value = data
            }
        }
    } catch (err) {
        console.error("Failed to load comprehensive stats:", err)
    }
}

const fetchKeywords = async () => {
    try {
        const response = await fetch(`${API_BASE}/analysis/keywords`)
        if (response.ok) {
            const data = await response.json()
            blacklist.value = data.blacklist || []
            whitelist.value = data.whitelist || []
        }
    } catch (err) {
        console.error("Failed to load keywords:", err)
    }
}

let socketController = null

onMounted(() => {
    fetchKeywords()
    fetchComprehensiveStats()

    socketController = createReconnectableWebSocket('/ws', {
        onOpen: () => {
            console.log('Analysis WS Connected')
        },
        onMessage: (event) => {
            try {
                const msg = JSON.parse(event.data)
                if (msg.type === 'new_item' || msg.type === 'stats_update') {
                    fetchComprehensiveStats()
                    if (activeTab.value !== 'ai_judgement') {
                        fetchCategoryData()
                    }
                } else if (msg.type === 'item_updated' || msg.type === 'analysis_complete') {
                    fetchComprehensiveStats()
                    if (activeTab.value !== 'ai_judgement') {
                        fetchCategoryData()
                    }
                    if (msg.type === 'analysis_complete') {
                        const processed = msg.data?.processed ?? 0
                        const total = msg.data?.total ?? processed
                        setAnalysisStatus('success', 'AI 判断完成', `本次共处理 ${processed} / ${total} 条数据。`)
                        if (processed > 0) {
                            customAlert('AI 判断完成', `本次共处理 ${processed} 条数据。`, 'success')
                        }
                    }
                } else if (msg.type === 'analysis_started') {
                    const total = msg.data?.total ?? 0
                    analysisProgress.value = { current: 0, total }
                    setAnalysisStatus('running', 'AI 判断进行中', `已开始后台执行，本次待处理 ${total} 条数据。`)
                } else if (msg.type === 'analysis_progress') {
                    analysisProgress.value = {
                        current: msg.data?.current ?? 0,
                        total: msg.data?.total ?? 0,
                    }
                    setAnalysisStatus(
                        'running',
                        'AI 判断进行中',
                        `正在分析第 ${analysisProgress.value.current} / ${analysisProgress.value.total} 条数据。`
                    )
                } else if (msg.type === 'analysis_empty') {
                    setAnalysisStatus('empty', '没有可分析数据', msg.data?.message || '当前筛选条件下没有匹配到需要判断的医疗数据。')
                    customAlert('没有可分析数据', msg.data?.message || '当前筛选条件下没有匹配到需要判断的医疗数据。', 'info')
                } else if (msg.type === 'analysis_error') {
                    setAnalysisStatus('error', 'AI 判断失败', msg.data?.message || '后台执行时发生错误。')
                    customAlert('AI 判断失败', msg.data?.message || '后台执行时发生错误。', 'error')
                }
            } catch (e) {
                console.error('Analysis WS Error:', e)
            }
        },
        onClose: () => {
            console.log('Analysis WS Disconnected, retrying...')
        },
    })
})

onUnmounted(() => {
    socketController?.close()
})

watch(isAddingBlacklist, (val) => {
    if (val) {
        nextTick(() => {
            if (blacklistInput.value) blacklistInput.value.focus()
        })
    }
})

watch(isAddingWhitelist, (val) => {
    if (val) {
        nextTick(() => {
            if (whitelistInput.value) whitelistInput.value.focus()
        })
    }
})

const confirmAddBlacklist = async () => {
    if (!isAdmin.value) return
    const kw = newBlacklistKeyword.value?.trim()
    if (kw) {
        try {
            const res = await fetch(`${API_BASE}/analysis/keywords`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ type: "BLACKLIST", keyword: kw })
            })
            if (res.ok) {
                await fetchKeywords()
            }
        } catch (e) {
            console.error("Failed to add blacklist keyword", e)
        }
    }
    newBlacklistKeyword.value = ''
    isAddingBlacklist.value = false
}

const removeBlacklist = async (id, index) => {
    if (!isAdmin.value) return
    try {
        const res = await fetch(`${API_BASE}/analysis/keywords/${id}`, { method: "DELETE" })
        if (res.ok) {
            blacklist.value.splice(index, 1)
        }
    } catch (e) {
        console.error("Failed to delete keyword", e)
    }
}

const confirmAddWhitelist = async () => {
    if (!isAdmin.value) return
    const kw = newWhitelistKeyword.value?.trim()
    if (kw) {
        try {
            const res = await fetch(`${API_BASE}/analysis/keywords`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ type: "WHITELIST", keyword: kw })
            })
            if (res.ok) {
                await fetchKeywords()
            }
        } catch (e) {
            console.error("Failed to add whitelist keyword", e)
        }
    }
    newWhitelistKeyword.value = ''
    isAddingWhitelist.value = false
}

const removeWhitelist = async (id, index) => {
    if (!isAdmin.value) return
    try {
        const res = await fetch(`${API_BASE}/analysis/keywords/${id}`, { method: "DELETE" })
        if (res.ok) {
            whitelist.value.splice(index, 1)
        }
    } catch (e) {
        console.error("Failed to delete keyword", e)
    }
}

const resetConfig = () => {
    if (!isAdmin.value) return
    openConfirm('确定要重置所有配置并恢复默认的黑白名单吗？此操作不可逆。', async () => {
        try {
            const res = await fetch(`${API_BASE}/analysis/keywords/reset`, { method: "POST" })
            if (res.ok) {
                await fetchKeywords()
                batchQuantity.value = 10
                isAllData.value = false
                selectedCountry.value = 'ALL'
                selectedRiskLevel.value = 'ALL'
                selectedDataType.value = 'ALL'
                customAlert("重置成功", "已成功恢复为默认的 7 个黑名单和 1 个白名单！", "success")
            } else {
                customAlert("重置失败", "重置请求失败，请检查网络或控制台。", "error")
            }
        } catch (e) {
            console.error(e)
            customAlert("网络错误", "网络请求失败，请重试。", "error")
        }
    })
}

const buildAnalysisFilters = (limit) => {
    const filters = { limit }
    if (selectedCountry.value !== 'ALL') filters.country = selectedCountry.value
    if (selectedRiskLevel.value !== 'ALL') filters.risk_level = selectedRiskLevel.value
    if (selectedDataType.value !== 'ALL') filters.category = selectedDataType.value
    return filters
}

const submitAnalysisRun = async (limit, estimatedCount) => {
    const filters = buildAnalysisFilters(limit)
    try {
        const res = await fetch(`${API_BASE}/analysis/run`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                batch_size: limit,
                filters: filters
            })
        })
        if (res.ok) {
            const mode = isAllData.value ? '全部数据 (最大500条)' : `${limit} 批次`
            analysisProgress.value = { current: 0, total: estimatedCount }
            setAnalysisStatus('running', 'AI 判断任务已提交', `已提交后台执行请求，预计处理 ${estimatedCount} 条数据，判断范围：${mode}。`)
            customAlert(
                "任务已提交", 
                `⚡ 开始后台执行 AI 判断\n\n- 当前筛选预计命中：${estimatedCount} 条\n- 判断范围：${mode}\n- 黑白名单规则已实时生效\n\n可前往"地区监控"查看风险处理进度！`, 
                "info"
            )
        } else {
            const err = await res.json()
            customAlert("执行失败", err.detail || '未知错误', "error")
        }
    } catch (e) {
        customAlert("网络请求失败", "请检查后端服务是否启动。", "error")
    }
}

const executeAI = async () => {
    if (!isAdmin.value) return
    const limit = isAllData.value ? 500 : parseInt(batchQuantity.value || 10)
    const filters = buildAnalysisFilters(limit)

    try {
        isEstimatingAnalysis.value = true
        const estimateRes = await fetch(`${API_BASE}/analysis/estimate`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                batch_size: limit,
                filters
            })
        })
        const estimateData = await estimateRes.json()

        if (!estimateRes.ok) {
            customAlert("预估失败", estimateData.detail || '无法预估当前筛选条件下的可分析数量。', "error")
            return
        }

        const total = Number(estimateData.total || 0)
        const estimated = Number(estimateData.estimated_to_process || 0)

        if (total <= 0 || estimated <= 0) {
            analysisProgress.value = { current: 0, total: 0 }
            setAnalysisStatus('empty', '没有可分析数据', '当前筛选条件下没有匹配到需要判断的医疗数据。')
            customAlert("没有可分析数据", "当前筛选条件下没有匹配到需要判断的医疗数据。", "info")
            return
        }

        const modeLine = isAllData.value
            ? `- 执行模式：全部数据（最多处理 500 条）`
            : `- 执行模式：指定批次（本次最多处理 ${limit} 条）`
        const countLine = isAllData.value
            ? `- 当前筛选命中：${total} 条\n- 本次预计处理：${estimated} 条`
            : `- 当前筛选命中：${total} 条\n- 受批次限制，本次预计处理：${estimated} 条`

        openConfirm(
            `即将执行医疗 AI 判断。\n\n${countLine}\n${modeLine}\n- 黑白名单规则将先于 AI 生效\n\n是否继续？`,
            async () => {
                await submitAnalysisRun(limit, estimated)
            }
        )
    } catch (e) {
        customAlert("网络请求失败", "无法预估当前筛选条件，请检查后端服务是否启动。", "error")
    } finally {
        isEstimatingAnalysis.value = false
    }
}

const rejudgeWhitelistData = async () => {
    if (!isAdmin.value) return
    try {
        const res = await fetch(`${API_BASE}/analysis/rejudge-whitelist`, {
            method: "POST",
        })
        if (res.ok) {
            customAlert(
                "任务已提交",
                "已开始重新判断白名单数据。\n\n- 仅处理命中白名单的医疗数据\n- 白名单保护规则仍然生效",
                "info"
            )
        } else {
            const err = await res.json()
            customAlert("执行失败", err.detail || '未知错误', "error")
        }
    } catch (e) {
        customAlert("网络请求失败", "请检查后端服务是否启动。", "error")
    }
}

const exportAnalysisKeywords = async () => {
    if (!isAdmin.value) return
    try {
        const res = await fetch(`${API_BASE}/analysis/keywords/export`)
        const data = await res.json()
        if (!res.ok) {
            customAlert('导出失败', data.detail || '未知错误', 'error')
            return
        }
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
        const url = URL.createObjectURL(blob)
        const link = document.createElement('a')
        link.href = url
        link.download = `medical_ai_keywords_${new Date().toISOString().slice(0, 10)}.json`
        link.click()
        URL.revokeObjectURL(url)
    } catch (e) {
        customAlert('导出失败', '无法导出关键词，请稍后重试。', 'error')
    }
}

</script>

<style scoped>
/* Sleek elegant scrollbar for the stats row */
.custom-scrollbar::-webkit-scrollbar {
  height: 8px;
}
.custom-scrollbar::-webkit-scrollbar-track {
  background: transparent;
  border-radius: 8px;
}
.custom-scrollbar::-webkit-scrollbar-thumb {
  background-color: #cbd5e1; /* slate-300 */
  border-radius: 8px;
  border: 2px solid transparent;
  background-clip: padding-box;
}
.custom-scrollbar::-webkit-scrollbar-thumb:hover {
  background-color: #94a3b8; /* slate-400 */
}
</style>
