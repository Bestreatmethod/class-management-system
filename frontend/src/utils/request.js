import axios from 'axios'

// 后端接口统一前缀 /api/v1；开发期由 Vite 代理转发到 Flask(5000)
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '/api/v1',
  timeout: 15000,
})

// 请求拦截：统一带 JWT
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// 响应拦截：直接返回 {code,msg,data} 信封；401 清登录态并跳登录
api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const res = error.response
    if (res && res.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      if (location.pathname !== '/login') location.href = '/login'
    }
    return Promise.reject(
      res ? res.data : { code: -1, msg: '网络错误，请检查后端是否启动', data: null }
    )
  }
)

export default api
