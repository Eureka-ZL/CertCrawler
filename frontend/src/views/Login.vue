<template>
  <div class="font-[Inter,ui-sans-serif,system-ui,sans-serif] min-h-screen bg-slate-50 flex items-center justify-center p-6 selection:bg-violet-500/30">
    <!-- Main Card -->
    <div class="w-full max-w-[420px] bg-white rounded-3xl shadow-[0_8px_40px_rgba(0,0,0,0.04)] ring-1 ring-slate-100 p-8 sm:p-10">
      
      <!-- Logo -->
      <div class="mx-auto w-[48px] h-[48px] bg-violet-600 rounded-[14px] flex items-center justify-center shadow-md shadow-violet-500/30 mb-6">
        <svg class="w-6 h-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
           <path stroke-linecap="round" stroke-linejoin="round" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
        </svg>
      </div>

      <!-- Title -->
      <h1 class="text-2xl font-bold text-center text-slate-900 mb-8 tracking-tight">欢迎登录 EveCert</h1>

      <!-- Form -->
      <form @submit.prevent="handleLogin" class="space-y-4">
        
        <!-- Username -->
        <div>
          <label class="block text-[11px] font-bold text-slate-500 mb-1.5 px-0.5">用户名</label>
          <div class="relative">
            <div class="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none">
              <svg class="h-4 w-4 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
              </svg>
            </div>
            <input 
              v-model.trim="form.username"
              type="text"
              class="w-full h-11 pl-10 pr-4 rounded-xl border border-slate-200 bg-white text-sm text-slate-900 focus:outline-none focus:border-violet-500 focus:ring-4 focus:ring-violet-500/10 transition-all font-medium placeholder:text-slate-400 placeholder:font-normal"
              placeholder="请输入用户名"
            />
          </div>
        </div>

        <!-- Password -->
        <div>
           <label class="block text-[11px] font-bold text-slate-500 mb-1.5 px-0.5">密码</label>
           <div class="relative">
             <div class="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none">
               <svg class="h-4 w-4 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                 <path stroke-linecap="round" stroke-linejoin="round" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
               </svg>
             </div>
             <input 
               v-model="form.password"
               type="password"
               class="w-full h-11 pl-10 pr-4 rounded-xl border border-slate-200 bg-white text-sm text-slate-900 focus:outline-none focus:border-violet-500 focus:ring-4 focus:ring-violet-500/10 transition-all font-medium placeholder:text-slate-400 placeholder:font-normal"
               placeholder="请输入密码"
             />
           </div>
        </div>

        <!-- Error message -->
        <div v-if="errorMessage" class="text-[13px] text-rose-500 flex items-center px-1 gap-1.5 py-1">
           <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>
           {{ errorMessage }}
        </div>

        <!-- Submit -->
        <button 
           type="submit"
           :disabled="submitting"
           class="w-full h-11 mt-3 bg-violet-400 hover:bg-violet-500 text-white rounded-xl font-semibold text-[15px] transition-all shadow-sm shadow-violet-500/20 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
        >
           <svg v-if="submitting" class="animate-spin h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
           </svg>
           {{ submitting ? '验证中...' : '继续' }}
        </button>

      </form>

      <!-- Divider -->
      <div class="flex items-center my-6">
         <div class="flex-1 border-t border-slate-100"></div>
         <span class="px-3 text-[12px] text-slate-400 font-medium">或一键登入环境</span>
         <div class="flex-1 border-t border-slate-100"></div>
      </div>

      <!-- Demo Accounts (as Google/Apple style buttons) -->
      <div class="space-y-3">
         <button @click="fillAdmin" type="button" class="w-full h-11 flex items-center justify-center gap-3 border border-slate-200 rounded-xl bg-white hover:bg-slate-50 transition-colors shadow-sm">
            <svg class="w-[18px] h-[18px] text-emerald-500" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
            </svg>
            <span class="text-[14px] font-semibold text-slate-700">作为管理员体验</span>
         </button>
         
         <button @click="fillViewer" type="button" class="w-full h-11 flex items-center justify-center gap-3 border border-slate-200 rounded-xl bg-white hover:bg-slate-50 transition-colors shadow-sm">
            <svg class="w-[18px] h-[18px] text-slate-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>
            </svg>
            <span class="text-[14px] font-semibold text-slate-700">作为普通角色体验</span>
         </button>
      </div>

      <!-- Terms -->
      <p class="text-[11px] text-slate-400 text-center mt-8 px-4 leading-relaxed">
         继续操作即表示您同意我们的 <a href="#" class="underline hover:text-slate-500">服务条款</a> 和 <a href="#" class="underline hover:text-slate-500">隐私政策</a>。
      </p>

    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { login } from '../utils/auth'

const router = useRouter()
const route = useRoute()

const form = reactive({
  username: '',
  password: '',
})

const submitting = ref(false)
const errorMessage = ref('')

async function handleLogin() {
  if (!form.username || !form.password) {
    errorMessage.value = '请输入用户名和密码'
    return
  }

  submitting.value = true
  errorMessage.value = ''

  try {
    await login(form.username, form.password)
    const redirectTarget = typeof route.query.redirect === 'string' ? route.query.redirect : '/'
    await router.replace(redirectTarget || '/')
  } catch (error) {
    errorMessage.value = error?.message || '登录失败，请稍后重试'
  } finally {
    submitting.value = false
  }
}

// 快速填入演示账号并登入，模拟类似 Google/Apple 一键授权的效果
function fillAdmin() {
  form.username = 'admin'
  form.password = 'admin123456'
  handleLogin()
}

function fillViewer() {
  form.username = 'viewer'
  form.password = 'viewer123456'
  handleLogin()
}
</script>
