export default defineNuxtRouteMiddleware((to) => {
  if (import.meta.server) return

  const publicPages = ['/login', '/register', '/landing']
  const isPublic = publicPages.includes(to.path)
  const hasToken = !!localStorage.getItem('access_token')

  if (!hasToken && !isPublic) {
    return navigateTo('/landing')
  }

  if (hasToken && (to.path === '/login' || to.path === '/landing')) {
    return navigateTo('/')
  }
})
