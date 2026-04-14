import { createApp } from 'vue'
import axios from 'axios'
import './style.css'
import App from './App.vue'
import router from './router'
import { clearAuthState, getAuthToken } from './utils/auth'

axios.interceptors.request.use((config) => {
    config.headers = config.headers || {}
    const token = getAuthToken()
    if (token) {
        config.headers.Authorization = `Bearer ${token}`
    }
    return config
})

axios.interceptors.response.use(
    (response) => response,
    async (error) => {
        if (error?.response?.status === 401) {
            clearAuthState()
            if (router.currentRoute.value.path !== '/login') {
                await router.replace('/login')
            }
        }
        return Promise.reject(error)
    }
)

createApp(App)
    .use(router)
    .mount('#app')
