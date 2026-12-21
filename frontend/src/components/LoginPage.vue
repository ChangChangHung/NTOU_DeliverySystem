<script setup lang="ts">
import { ref } from 'vue'
import { currentUser, logout, saveLogin } from '../lib/auth'

const mode = ref<'login' | 'register'>('login')
const userName = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')
const notice = ref('')
const user = currentUser()

// 登入完回到原本的頁面（只接受本站的網址，避免被導到別的網站）
const params = new URLSearchParams(window.location.search)
const nextUrl = new URL(params.get('next') ?? '/', window.location.origin)
const next = nextUrl.origin === window.location.origin ? nextUrl.pathname + nextUrl.search : '/'

if (params.get('expired')) notice.value = '登入已過期，請重新登入。'

async function postJson(path: string, body: unknown, token?: string) {
  const response = await fetch(path, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(body),
  })
  const result = await response.json().catch(() => null)
  if (!response.ok) throw new Error(result?.message ?? result?.error ?? `伺服器回應錯誤（${response.status}）`)
  return result
}

async function submit() {
  if (!userName.value.trim() || !password.value) {
    error.value = '請輸入帳號和密碼。'
    return
  }

  loading.value = true
  error.value = ''

  try {
    if (mode.value === 'register') {
      await postJson('/api/add_new_user', { user_name: userName.value.trim(), password: password.value })
    }

    const result = await postJson('/api/verify_user', { user_name: userName.value.trim(), password: password.value })
    saveLogin(result.tokens.access_token, result.tokens.refresh_token, result.user)

    // 第一次登入時建立錢包；已經有錢包會回 409，不用處理
    await postJson('/api/create_wallet', {}, result.tokens.access_token).catch(() => {})

    window.location.assign(next)
  } catch (e) {
    error.value = e instanceof Error ? e.message : '登入失敗，請稍後再試。'
  } finally {
    loading.value = false
  }
}

async function onLogout() {
  await logout()
  window.location.reload()
}
</script>

<template>
  <div class="page">
    <h1>{{ mode === 'login' ? '登入' : '註冊' }}</h1>
    <p><a href="/">← 回點餐頁</a></p>

    <p v-if="user" class="notice" data-testid="already-login">
      目前登入：{{ user.user_name }}（#{{ user.user_id }}）
      <button type="button" @click="onLogout">登出</button>
    </p>
    <p v-if="notice" class="notice">{{ notice }}</p>

    <form class="form" @submit.prevent="submit">
      <label for="user-name">帳號</label>
      <input id="user-name" v-model="userName" data-testid="login-name" maxlength="20" autocomplete="username" />

      <label for="password">密碼</label>
      <input
        id="password"
        v-model="password"
        data-testid="login-password"
        type="password"
        maxlength="255"
        :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"
      />

      <p v-if="error" class="notice error" role="alert" data-testid="login-error">{{ error }}</p>

      <button type="submit" class="primary" data-testid="login-submit" :disabled="loading">
        {{ loading ? '處理中……' : mode === 'login' ? '登入' : '註冊並登入' }}
      </button>
    </form>

    <p class="switch">
      <template v-if="mode === 'login'">
        還沒有帳號？<a href="#" data-testid="to-register" @click.prevent="mode = 'register'">註冊</a>
      </template>
      <template v-else>
        已經有帳號？<a href="#" @click.prevent="mode = 'login'">登入</a>
      </template>
    </p>
  </div>
</template>

<style scoped>
.page {
  max-width: 400px;
  margin: 0 auto;
  padding: 20px;
  color: #333;
}

h1 {
  text-align: center;
}

a {
  color: #333;
}

.form {
  display: flex;
  flex-direction: column;
  gap: 8px;
  background: white;
  padding: 20px;
  border: 1px solid #ddd;
  border-radius: 10px;
}

input {
  padding: 8px;
  border: 1px solid #ccc;
  border-radius: 5px;
  font: inherit;
}

.notice {
  padding: 10px;
  background: #eee;
  border-radius: 5px;
}

.error {
  background: #fff1e8;
}

button {
  border: none;
  border-radius: 5px;
  padding: 8px 12px;
  cursor: pointer;
  background: #ddd;
}

.primary {
  margin-top: 8px;
  background: #333;
  color: white;
  padding: 10px;
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.switch {
  text-align: center;
  color: #666;
}
</style>
