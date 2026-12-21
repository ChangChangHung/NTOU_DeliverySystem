// 登入狀態：登入後拿到的 token 和使用者資料存在瀏覽器（localStorage），每個頁面共用。
// access token 1 小時就過期，過期時用 refresh token（30 天）換一張新的。

export interface LoginUser {
  user_id: number
  user_name: string
  user_state: string
}

const ACCESS_KEY = 'ntou:access_token'
const REFRESH_KEY = 'ntou:refresh_token'
const USER_KEY = 'ntou:user'

function read(key: string) {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}

export function currentUser(): LoginUser | null {
  try {
    const user = JSON.parse(read(USER_KEY) ?? 'null')
    return user && Number.isSafeInteger(user.user_id) && user.user_id > 0 ? user : null
  } catch {
    return null
  }
}

export function saveLogin(accessToken: string, refreshToken: string, user: LoginUser) {
  localStorage.setItem(ACCESS_KEY, accessToken)
  localStorage.setItem(REFRESH_KEY, refreshToken)
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export function clearLogin() {
  for (const key of [ACCESS_KEY, REFRESH_KEY, USER_KEY]) {
    try {
      localStorage.removeItem(key)
    } catch {
      // 瀏覽器不讓用 localStorage 時，本來就沒有登入資料
    }
  }
}

// 登入頁的網址，登入完會回到現在這一頁
export function loginUrl() {
  return `/login.html?next=${encodeURIComponent(location.pathname + location.search)}`
}

// 用 refresh token 換一張新的 access token
async function refreshAccessToken() {
  const refreshToken = read(REFRESH_KEY)
  if (!refreshToken) return false

  try {
    const response = await fetch('/api/refresh_token', {
      method: 'POST',
      headers: { Authorization: `Bearer ${refreshToken}` },
    })
    const result = await response.json()
    if (!response.ok || typeof result.access_token !== 'string') return false
    localStorage.setItem(ACCESS_KEY, result.access_token)
    return true
  } catch {
    return false
  }
}

// 呼叫後端：有登入就帶上 token。
// token 過期（401）或失效（422）時先換新的再試一次，還是不行就回登入頁。
export async function apiFetch(path: string, options: RequestInit = {}) {
  const send = () => {
    const headers = new Headers(options.headers)
    const token = read(ACCESS_KEY)
    if (token) headers.set('Authorization', `Bearer ${token}`)
    return fetch(path, { ...options, headers })
  }

  let response = await send()

  if ((response.status === 401 || response.status === 422) && read(ACCESS_KEY)) {
    if (await refreshAccessToken()) response = await send()

    if (response.status === 401 || response.status === 422) {
      clearLogin()
      window.location.assign(`${loginUrl()}&expired=1`)
    }
  }

  return response
}

// 登出：通知後端讓兩張 token 失效，再清掉瀏覽器裡的登入資料
export async function logout() {
  const accessToken = read(ACCESS_KEY)
  const refreshToken = read(REFRESH_KEY)

  try {
    if (accessToken) {
      await fetch('/api/logout', { method: 'POST', headers: { Authorization: `Bearer ${accessToken}` } })
    }
    if (refreshToken) {
      await fetch('/api/logout_refresh', { method: 'POST', headers: { Authorization: `Bearer ${refreshToken}` } })
    }
  } catch {
    // 連不到後端也照樣在這台電腦登出
  }

  clearLogin()
}
