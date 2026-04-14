<template>
  <router-view v-if="isLoginRoute" />

  <div v-else class="flex h-screen overflow-hidden bg-[#eef2f6]">
    <!-- Floating Sidebar (Always Visible) -->
    <aside 
      class="flex flex-col absolute z-40 left-4 top-4 bottom-4 bg-white/90 backdrop-blur-2xl rounded-3xl shadow-2xl border border-white/50 transition-all duration-500 cubic-bezier(0.4, 0, 0.2, 1) shrink-0 flex overflow-hidden"
      :class="isCollapsed ? 'w-20' : 'w-64'"
    >
      
      <!-- Logo -->
      <div class="flex items-center mb-8 mt-6 transition-all duration-500 mx-4 pl-1 h-10" :class="isCollapsed ? 'gap-0' : 'gap-3'">
         <div class="w-10 h-10 shrink-0 rounded-xl bg-indigo-600 flex items-center justify-center text-white shadow-lg shadow-indigo-500/30">
            <svg class="w-6 h-6 fill-current" viewBox="0 0 24 24"><path d="M12 24c6.627 0 12-5.373 12-12S18.627 0 12 0 0 5.373 0 12s5.373 12 12 12z" /></svg>
         </div>
         <div class="whitespace-nowrap overflow-hidden transition-all duration-500 ease-in-out" :class="{'max-w-0 opacity-0': isCollapsed, 'max-w-40 opacity-100': !isCollapsed}">
            <div class="font-['Outfit'] flex items-baseline leading-none pt-0.5">
                 <span class="text-slate-700 font-bold text-2xl tracking-tight">Eve</span>
                 <span class="text-indigo-600 font-black text-2xl tracking-tight">Cert</span>
            </div>
            <span class="font-['Outfit'] text-[10px] font-bold text-slate-400 uppercase tracking-[0.2em] relative top-0.5">Risk Monitor</span>
         </div>
      </div>

      <!-- Links -->
      <div class="space-y-8 flex-1 overflow-y-auto overflow-x-hidden no-scrollbar px-0">
        <!-- Group 1 -->
        <div>
          <h3 class="text-xs text-slate-400 font-bold tracking-wider transition-all duration-500 whitespace-nowrap overflow-hidden uppercase" :class="{'opacity-0 h-0 mb-0': isCollapsed, 'pl-6 opacity-100 h-4 mb-4': !isCollapsed}">认证风险管理</h3>
          <ul class="space-y-2">
             <li>
               <router-link to="/" custom v-slot="{ href, navigate, isExactActive }">
                 <a :href="href" @click="navigate" 
                   class="group flex items-center transition-all duration-500 relative overflow-hidden mx-[15px] gap-0"
                   :class="[isExactActive ? 'bg-slate-900 text-white shadow-xl shadow-slate-900/20' : 'text-slate-500 hover:text-slate-800 hover:bg-slate-100', isCollapsed ? 'rounded-full' : 'rounded-xl']">
                   <div class="w-12 h-12 flex items-center justify-center shrink-0">
                        <LayoutDashboardIcon class="w-6 h-6 transition-colors" :class="isExactActive ? 'text-white' : 'text-slate-400 group-hover:text-slate-600'" />
                   </div>
                   <span class="text-sm font-bold whitespace-nowrap overflow-hidden transition-all duration-500 ease-in-out" :class="{'max-w-0 opacity-0': isCollapsed, 'max-w-40 opacity-100 pl-1': !isCollapsed}">地区监控</span>
                 </a>
               </router-link>
             </li>
             
             <li>
               <router-link to="/high-risk" custom v-slot="{ href, navigate, isActive }">
                 <a :href="href" @click="navigate" 
                   class="group flex items-center transition-all duration-500 relative overflow-hidden mx-[15px] gap-0"
                   :class="[isActive ? 'bg-[#ff5252] text-white shadow-xl shadow-rose-500/30' : 'text-slate-500 hover:text-slate-800 hover:bg-slate-100', isCollapsed ? 'rounded-full' : 'rounded-xl']">
                   <div class="w-12 h-12 flex items-center justify-center shrink-0">
                       <AlertTriangleIcon class="w-6 h-6 transition-colors" :class="isActive ? 'text-white' : 'text-slate-400 group-hover:text-slate-600'" />
                   </div>
                   <span class="text-sm font-bold whitespace-nowrap overflow-hidden transition-all duration-500 ease-in-out" :class="{'max-w-0 opacity-0': isCollapsed, 'max-w-40 opacity-100 pl-1': !isCollapsed}">风险预警</span>
                 </a>
               </router-link>
             </li>

             <li>
               <router-link to="/data-processing" custom v-slot="{ href, navigate, isActive }">
                 <a :href="href" @click="navigate" 
                   class="group flex items-center transition-all duration-500 relative overflow-hidden mx-[15px] gap-0"
                   :class="[isActive ? 'bg-indigo-600 text-white shadow-xl shadow-indigo-500/30' : 'text-slate-500 hover:text-slate-800 hover:bg-slate-100', isCollapsed ? 'rounded-full' : 'rounded-xl']">
                   <div class="w-12 h-12 flex items-center justify-center shrink-0">
                        <DatabaseIcon class="w-6 h-6 transition-colors" :class="isActive ? 'text-white' : 'text-slate-400 group-hover:text-slate-600'" />
                   </div>
                   <span class="text-sm font-bold whitespace-nowrap overflow-hidden transition-all duration-500 ease-in-out" :class="{'max-w-0 opacity-0': isCollapsed, 'max-w-40 opacity-100 pl-1': !isCollapsed}">数据中心</span>
                 </a>
               </router-link>
             </li>

             <li>
               <router-link to="/news" custom v-slot="{ href, navigate, isActive }">
                 <a :href="href" @click="navigate" 
                   class="group flex items-center transition-all duration-500 relative overflow-hidden mx-[15px] gap-0"
                   :class="[isActive ? 'bg-slate-900 text-white shadow-xl shadow-slate-900/20' : 'text-slate-500 hover:text-slate-800 hover:bg-slate-100', isCollapsed ? 'rounded-full' : 'rounded-xl']">
                   <div class="w-12 h-12 flex items-center justify-center shrink-0">
                        <CalendarClockIcon class="w-6 h-6 transition-colors" :class="isActive ? 'text-white' : 'text-slate-400 group-hover:text-slate-600'" />
                   </div>
                   <span class="text-sm font-bold whitespace-nowrap overflow-hidden transition-all duration-500 ease-in-out" :class="{'max-w-0 opacity-0': isCollapsed, 'max-w-40 opacity-100 pl-1': !isCollapsed}">定时任务</span>
                 </a>
               </router-link>
             </li>

             <li v-if="isAdmin">
               <router-link to="/admin/users" custom v-slot="{ href, navigate, isActive }">
                 <a :href="href" @click="navigate" 
                   class="group flex items-center transition-all duration-500 relative overflow-hidden mx-[15px] gap-0"
                   :class="[isActive ? 'bg-indigo-600 text-white shadow-xl shadow-indigo-500/30' : 'text-slate-500 hover:text-slate-800 hover:bg-slate-100', isCollapsed ? 'rounded-full' : 'rounded-xl']">
                   <div class="w-12 h-12 flex items-center justify-center shrink-0">
                        <UsersIcon class="w-6 h-6 transition-colors" :class="isActive ? 'text-white' : 'text-slate-400 group-hover:text-slate-600'" />
                   </div>
                   <span class="text-sm font-bold whitespace-nowrap overflow-hidden transition-all duration-500 ease-in-out" :class="{'max-w-0 opacity-0': isCollapsed, 'max-w-40 opacity-100 pl-1': !isCollapsed}">用户管理</span>
                 </a>
               </router-link>
             </li>
          </ul>
        </div>

        <!-- Group 2 -->
        <div>
          <h3 class="text-xs text-slate-400 font-bold tracking-wider transition-all duration-500 whitespace-nowrap overflow-hidden uppercase" :class="{'opacity-0 h-0 mb-0': isCollapsed, 'pl-6 opacity-100 h-4 mb-4': !isCollapsed}">医疗认证风险</h3>
          <ul class="space-y-2">
             <li>
               <router-link to="/medical/high-risk" custom v-slot="{ href, navigate, isActive }">
                 <a :href="href" @click="navigate" 
                   class="group flex items-center transition-all duration-500 relative overflow-hidden mx-[15px] gap-0"
                   :class="[isActive ? 'bg-[#ff5252] text-white shadow-xl shadow-rose-500/30' : 'text-slate-500 hover:text-slate-800 hover:bg-slate-100', isCollapsed ? 'rounded-full' : 'rounded-xl']">
                   <div class="w-12 h-12 flex items-center justify-center shrink-0">
                       <AlertTriangleIcon class="w-6 h-6 transition-colors" :class="isActive ? 'text-white' : 'text-slate-400 group-hover:text-slate-600'" />
                   </div>
                   <span class="text-sm font-bold whitespace-nowrap overflow-hidden transition-all duration-500 ease-in-out" :class="{'max-w-0 opacity-0': isCollapsed, 'max-w-40 opacity-100 pl-1': !isCollapsed}">高风险数据</span>
                 </a>
               </router-link>
             </li>

             <li>
               <router-link to="/medical/analysis" custom v-slot="{ href, navigate, isActive }">
                 <a :href="href" @click="navigate" 
                   class="group flex items-center transition-all duration-500 relative overflow-hidden mx-[15px] gap-0"
                   :class="[isActive ? 'bg-indigo-600 text-white shadow-xl shadow-indigo-500/30' : 'text-slate-500 hover:text-slate-800 hover:bg-slate-100', isCollapsed ? 'rounded-full' : 'rounded-xl']">
                   <div class="w-12 h-12 flex items-center justify-center shrink-0">
                        <FlaskConicalIcon class="w-6 h-6 transition-colors" :class="isActive ? 'text-white' : 'text-slate-400 group-hover:text-slate-600'" />
                   </div>
                   <span class="text-sm font-bold whitespace-nowrap overflow-hidden transition-all duration-500 ease-in-out" :class="{'max-w-0 opacity-0': isCollapsed, 'max-w-40 opacity-100 pl-1': !isCollapsed}">数据分析</span>
                 </a>
               </router-link>
             </li>

             <li>
               <router-link to="/medical/scheduler" custom v-slot="{ href, navigate, isActive }">
                 <a :href="href" @click="navigate" 
                   class="group flex items-center transition-all duration-500 relative overflow-hidden mx-[15px] gap-0"
                   :class="[isActive ? 'bg-slate-900 text-white shadow-xl shadow-slate-900/20' : 'text-slate-500 hover:text-slate-800 hover:bg-slate-100', isCollapsed ? 'rounded-full' : 'rounded-xl']">
                   <div class="w-12 h-12 flex items-center justify-center shrink-0">
                        <ClockIcon class="w-6 h-6 transition-colors" :class="isActive ? 'text-white' : 'text-slate-400 group-hover:text-slate-600'" />
                   </div>
                   <span class="text-sm font-bold whitespace-nowrap overflow-hidden transition-all duration-500 ease-in-out" :class="{'max-w-0 opacity-0': isCollapsed, 'max-w-40 opacity-100 pl-1': !isCollapsed}">爬虫调度平台</span>
                 </a>
               </router-link>
             </li>
          </ul>
        </div>
      </div>

      <!-- Collapse Toggle (Refined) -->
      <div class="px-0 mt-auto">
        <button 
           @click="toggleSidebar"
           class="group flex items-center transition-all duration-500 w-full hover:bg-slate-50"
        >
            <div class="mx-[15px] w-12 h-12 flex items-center justify-center shrink-0 text-slate-400 group-hover:text-indigo-600 transition-colors">
                <ChevronLeftIcon class="w-5 h-5 transition-transform duration-500" :class="{'rotate-180': isCollapsed}" />
            </div>
            <div class="text-left whitespace-nowrap overflow-hidden transition-all duration-500 ease-in-out" :class="{'max-w-0 opacity-0': isCollapsed, 'max-w-40 opacity-100 pl-1': !isCollapsed}">
                <span class="text-sm font-semibold text-slate-500 group-hover:text-indigo-600 transition-colors">收起侧边栏</span>
            </div>
        </button>
      </div>

      <!-- User Profile (Bottom) -->
      <div class="px-0 pb-5 pt-2 border-t border-slate-100/60 transition-all duration-500 cursor-default group">
           <div class="flex items-center transition-all duration-500">
               <!-- Logout Button slot matching nav icons -->
               <div class="mx-[15px] w-12 h-12 flex items-center justify-center shrink-0">
                   <button
                     @click="handleLogout"
                     class="flex h-10 w-10 items-center justify-center rounded-xl bg-white border border-slate-200 text-slate-400 shadow-sm transition-all hover:bg-rose-50 hover:border-rose-200 hover:text-rose-500 hover:shadow"
                     title="退出登录"
                   >
                     <LogOutIcon class="h-[18px] w-[18px] ml-0.5" />
                   </button>
               </div>
               
               <!-- User Info, No Avatar -->
               <div class="flex flex-col text-left whitespace-nowrap overflow-hidden transition-all duration-500 ease-in-out" 
                    :class="isCollapsed ? 'max-w-0 opacity-0' : 'max-w-[120px] opacity-100 pl-1'">
                   <div class="truncate text-[13px] font-bold text-slate-700 leading-none mb-1.5">{{ currentUser?.display_name || currentUser?.username || '未登录' }}</div>
                   <div class="text-[11px] font-medium text-slate-400 leading-none">{{ formatRoleLabel() }}</div>
               </div>
           </div>
      </div>
    </aside>

    <!-- Content Area -->
    <div 
        id="main-scroll-container"
        class="relative flex flex-col flex-1 overflow-y-scroll overflow-x-hidden transition-all duration-500 cubic-bezier(0.4, 0, 0.2, 1) scrollbar-gutter-stable"
        :class="isCollapsed ? 'ml-[7rem]' : 'ml-[18rem]'"
    >
      <!-- Top Bar (Hidden always as requested) -->
      <header class="hidden sticky top-0 bg-white/80 backdrop-blur-md border-b border-white/50 z-30 px-4 py-3 flex items-center justify-between mb-4 mt-2 mx-4 rounded-2xl shadow-sm">
          <div class="flex items-center gap-3">
              <div class="w-8 h-8 rounded-xl bg-indigo-600 flex items-center justify-center text-white">
                 <svg class="w-4 h-4 fill-current" viewBox="0 0 24 24"><path d="M12 24c6.627 0 12-5.373 12-12S18.627 0 12 0 0 5.373 0 12s5.373 12 12 12z" /></svg>
              </div>
              <span class="text-slate-800 font-bold text-lg">EveCert</span>
          </div>
          <button class="p-2 bg-slate-100 rounded-xl text-slate-600">
               <svg class="w-6 h-6 fill-current" viewBox="0 0 24 24"><rect x="4" y="5" width="16" height="2"/><rect x="4" y="11" width="16" height="2"/><rect x="4" y="17" width="16" height="2"/></svg>
          </button>
      </header>

      <main class="w-full max-w-[1920px] mx-auto py-4 lg:py-6 pr-4 lg:pr-8 pl-4 lg:pl-4 transition-all duration-300">
         <router-view v-slot="{ Component }">
           <keep-alive>
             <component :is="Component" />
           </keep-alive>
         </router-view>
      </main>
    </div>
  </div>
</template>

<style>
/* Stabilize scrollbar to prevent layout shift */
.scrollbar-gutter-stable {
    scrollbar-gutter: stable;
}
/* Hide scrollbar for Chrome, Safari and Opera */
.no-scrollbar::-webkit-scrollbar {
    display: none;
}
/* Hide scrollbar for IE, Edge and Firefox */
.no-scrollbar {
    -ms-overflow-style: none;  /* IE and Edge */
    scrollbar-width: none;  /* Firefox */
}
</style>

<script setup>
import { 
    LayoutDashboardIcon, DatabaseIcon, SearchIcon, CalendarClockIcon, AlertTriangleIcon, BarChart2Icon, BotIcon,
    BellIcon, ChevronDownIcon, ChevronLeftIcon, FlaskConicalIcon, ClockIcon, LogOutIcon, UsersIcon
} from 'lucide-vue-next'
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { currentUser, formatRoleLabel, isAdmin, logout, syncAuthState } from './utils/auth'

const isCollapsed = ref(false)
const route = useRoute()
const router = useRouter()

const toggleSidebar = () => {
    isCollapsed.value = !isCollapsed.value
}

const isLoginRoute = computed(() => route.path === '/login')

const userInitial = computed(() => {
    const label = currentUser.value?.display_name || currentUser.value?.username || 'U'
    return label.trim().charAt(0).toUpperCase() || 'U'
})

async function handleLogout() {
    await logout()
    await router.replace('/login')
}

onMounted(() => {
    syncAuthState()
})
</script>
