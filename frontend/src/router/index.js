import { createRouter, createWebHistory } from 'vue-router'
import { authReady, currentUser, hasAuthToken, syncAuthState } from '../utils/auth'

const Dashboard = () => import('../views/Dashboard.vue')
const News = () => import('../views/News.vue')
const DataProcessing = () => import('../views/DataProcessing.vue')
const CrawlerScheduler = () => import('../views/CrawlerScheduler.vue')
const MedicalScheduler = () => import('../views/medical/Scheduler.vue')
const Login = () => import('../views/Login.vue')
const AdminUsers = () => import('../views/AdminUsers.vue')
const Placeholder = { template: '<div class="p-8 text-2xl font-bold text-gray-500">Coming Soon</div>' }

const routes = [
    {
        path: '/login',
        name: 'Login',
        component: Login,
        meta: { public: true }
    },
    {
        path: '/',
        name: 'Dashboard',
        component: Dashboard
    },
    {
        path: '/news',
        name: 'News',
        component: News
    },
    {
        path: '/admin/users',
        name: 'AdminUsers',
        component: AdminUsers,
        meta: { adminOnly: true }
    },
    {
        path: '/data-processing',
        name: 'DataProcessing',
        component: DataProcessing
    },
    {
        path: '/high-risk',
        name: 'HighRiskData',
        component: () => import('../views/HighRiskData.vue')
    },
    {
        path: '/scheduler',
        name: 'CrawlerScheduler',
        component: CrawlerScheduler
    },
    {
        path: '/medical/scheduler',
        name: 'MedicalScheduler',
        component: MedicalScheduler
    },
    {
        path: '/medical/high-risk',
        name: 'MedicalHighRisk',
        component: () => import('../views/medical/MedicalHighRisk.vue')
    },
    {
        path: '/medical/analysis',
        name: 'MedicalAnalysis',
        component: () => import('../views/medical/Analysis.vue')
    },
    // Placeholders for other menu items
    { path: '/data-management', component: Placeholder },
    { path: '/data-analysis', component: Placeholder },
]

const router = createRouter({
    history: createWebHistory(),
    routes
})

router.beforeEach(async (to) => {
    if (!authReady.value) {
        await syncAuthState()
    }

    if (to.meta.public) {
        if (to.path === '/login' && hasAuthToken() && currentUser.value) {
            return '/'
        }
        return true
    }

    if (!hasAuthToken() || !currentUser.value) {
        return {
            path: '/login',
            query: to.fullPath && to.fullPath !== '/' ? { redirect: to.fullPath } : {},
        }
    }

    if (to.meta.adminOnly && currentUser.value.role !== 'admin') {
        return '/'
    }

    return true
})

export default router
