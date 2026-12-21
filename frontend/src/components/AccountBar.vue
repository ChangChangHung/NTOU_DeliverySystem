<script setup lang="ts">
import { currentUser, loginUrl, logout } from '../lib/auth'

// 每一頁上方都顯示目前登入的帳號
const user = currentUser()

async function onLogout() {
  await logout()
  window.location.reload()
}
</script>

<template>
  <p class="account-bar" data-testid="account-bar">
    <template v-if="user">
      目前登入：{{ user.user_name }}（#{{ user.user_id }}）
      <button type="button" data-testid="logout" @click="onLogout">登出</button>
    </template>
    <template v-else>
      尚未登入，<a :href="loginUrl()" data-testid="login-link">登入或註冊</a>後才能下單、接單
    </template>
  </p>
</template>

<style scoped>
.account-bar {
  text-align: center;
  color: #666;
  font-size: 14px;
}

a {
  color: #333;
}

button {
  margin-left: 8px;
  border: 1px solid #ccc;
  border-radius: 5px;
  padding: 2px 10px;
  background: white;
  cursor: pointer;
}
</style>
