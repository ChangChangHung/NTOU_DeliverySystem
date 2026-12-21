<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue'
import { callApi } from '../lib/api'
import { currentUser } from '../lib/auth'

interface ChatMessage {
  sender_id: number
  receiver_id: number
  time_stamp: string
  msg: string
}

// 配送中的訂單，買家和外送員可以互傳訊息
const props = defineProps<{ otherId: number; otherLabel: string }>()

const myId = currentUser()?.user_id
const open = ref(false)
const messages = ref<ChatMessage[]>([])
const text = ref('')
const sending = ref(false)
const error = ref('')
let timer: number | undefined

async function loadMessages() {
  try {
    const result = await callApi('get_all_msg', { receiver_id: props.otherId })
    messages.value = result.messages
    error.value = ''
  } catch (e) {
    error.value = e instanceof Error ? e.message : '無法取得聊天紀錄。'
  }
}

// 打開時每 5 秒更新一次，收起來就停止
function toggle() {
  open.value = !open.value
  window.clearInterval(timer)

  if (open.value) {
    void loadMessages()
    timer = window.setInterval(loadMessages, 5000)
  }
}

async function send() {
  if (!text.value.trim() || sending.value) return
  sending.value = true

  try {
    await callApi('post_msg', { receiver_id: props.otherId, msg: text.value.trim() })
    text.value = ''
    await loadMessages()
  } catch (e) {
    // 後端時間只到秒，同一秒送兩則會失敗，這時請使用者慢一點再送
    error.value = e instanceof Error ? `${e.message}（請稍等一下再送）` : '訊息沒有送出，請再試一次。'
  } finally {
    sending.value = false
  }
}

onBeforeUnmount(() => window.clearInterval(timer))
</script>

<template>
  <div class="chat" data-testid="order-chat">
    <button type="button" data-testid="toggle-chat" @click="toggle">
      {{ open ? '收起聊天' : `和${otherLabel}聊天` }}
    </button>

    <div v-if="open" class="chat-box">
      <p v-if="messages.length === 0" class="empty">還沒有訊息</p>

      <p
        v-for="(message, index) in messages"
        :key="index"
        class="chat-message"
        data-testid="chat-message"
      >
        <strong>{{ message.sender_id === myId ? '我' : otherLabel }}：</strong>{{ message.msg }}
        <span class="time">{{ message.time_stamp.slice(11, 16) }}</span>
      </p>

      <form class="chat-form" @submit.prevent="send">
        <input v-model="text" data-testid="chat-input" maxlength="500" placeholder="輸入訊息" />
        <button type="submit" data-testid="chat-send" :disabled="sending || !text.trim()">送出</button>
      </form>

      <p v-if="error" class="error" role="alert">{{ error }}</p>
    </div>
  </div>
</template>

<style scoped>
.chat {
  margin-top: 10px;
}

.chat-box {
  margin-top: 8px;
  padding: 10px;
  border: 1px solid #ddd;
  border-radius: 5px;
  background: #fafafa;
}

.chat-message {
  margin: 0 0 6px;
}

.empty,
.time {
  color: #888;
  font-size: 13px;
}

.time {
  margin-left: 6px;
}

.chat-form {
  display: flex;
  gap: 8px;
}

.chat-form input {
  flex: 1;
  padding: 6px;
  border: 1px solid #ccc;
  border-radius: 5px;
  font: inherit;
}

.error {
  color: #992e25;
}

button {
  border: none;
  border-radius: 5px;
  padding: 6px 12px;
  cursor: pointer;
  background: #ddd;
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}
</style>
