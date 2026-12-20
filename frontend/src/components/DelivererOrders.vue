<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { stateText, useOrderTracking } from '../lib/orderTracking'
import { arrivalTime, deliveryFee } from '../lib/deliveryEstimate'
import { currentUser } from '../lib/auth'
import { callApi, walletBalance } from '../lib/api'
import AccountBar from './AccountBar.vue'
import OrderChat from './OrderChat.vue'

// 外送員就是目前登入的帳號
const DELIVERER_ID = currentUser()?.user_id ?? null
const { orders, loading, error, notice, pendingAction, lastUpdated, online, blocked, loadOrders, changeOrder, key } = useOrderTracking('deliverer', DELIVERER_ID)

const balance = ref('')
// 用手機掃買家的 QR code 會打開這頁，網址後面帶著 ?qr=...
const qrToken = ref(new URLSearchParams(window.location.search).get('qr') ?? '')
const paying = ref(false)
const payMessage = ref('')
const payError = ref('')

async function loadWallet() {
  if (DELIVERER_ID === null) return
  try {
    balance.value = await walletBalance()
  } catch {
    balance.value = ''
  }
}

function refresh() {
  void loadOrders()
  void loadWallet()
}

// 結算：後端會從買家錢包扣款、轉進外送員錢包，訂單變成已完成
async function pay() {
  if (!qrToken.value.trim() || paying.value) return
  if (!window.confirm('確定已經把餐點交給買家，要結算這筆訂單嗎？')) return

  paying.value = true
  payMessage.value = ''
  payError.value = ''

  try {
    const result = await callApi('delivery_payment', { qr_token: qrToken.value.trim() })
    payMessage.value = `結算成功：收到 NT$ ${result.order.total_cost}，你的錢包餘額 NT$ ${result.wallets.deliverer_balance}。`
    qrToken.value = ''
    // 拿掉網址上的 ?qr=，重新整理時不會再結算一次
    window.history.replaceState(null, '', window.location.pathname)
    refresh()
  } catch (e) {
    payError.value = e instanceof Error ? e.message : '結算失敗，請稍後再試。'
  } finally {
    paying.value = false
  }
}

onMounted(loadWallet)
</script>

<template>
  <div class="page">
    <h1>我的外送單</h1>
    <AccountBar />
    <p v-if="balance" class="account" data-testid="wallet-balance">錢包餘額：NT$ {{ balance }}</p>
    <p><a href="/driver.html">← 回接單大廳</a></p>

    <section class="pay" data-testid="payment">
      <h2>結算訂單</h2>
      <p class="note">送到時，用手機相機掃描買家的 QR code 會打開這一頁；也可以把 QR code 內容貼在下面。</p>
      <div class="pay-form">
        <input v-model="qrToken" data-testid="qr-token" placeholder="QR code 內容" />
        <button
          class="primary"
          data-testid="pay-order"
          :disabled="!qrToken.trim() || paying || DELIVERER_ID === null"
          @click="pay"
        >
          {{ paying ? '結算中……' : '結算' }}
        </button>
      </div>
      <p v-if="payMessage" class="notice" role="status" data-testid="pay-message">{{ payMessage }}</p>
      <p v-if="payError" class="notice error" role="alert" data-testid="pay-error">{{ payError }}</p>
    </section>

    <div class="toolbar">
      <span>共 {{ orders.length }} 筆</span>
      <button data-testid="refresh-orders" :disabled="loading || !!pendingAction || !online || DELIVERER_ID === null" @click="refresh()">{{ loading ? "更新中……" : "重新整理" }}</button>
    </div>

    <p class="refresh-status" data-testid="refresh-status">{{ lastUpdated ? `上次更新：${lastUpdated}；每 15 秒自動更新` : '每 15 秒自動更新' }}</p>
    <p v-if="notice" class="notice" role="status" data-testid="action-notice">{{ notice }}</p>
    <p v-if="pendingAction" class="notice" role="status">正在處理訂單，請稍候……</p>
    <div v-if="error" class="notice error" role="alert" data-testid="orders-error">
      <p>{{ error }}</p>
      <p v-if="orders.length">下方保留上次查詢結果，更新成功後才能繼續操作。</p>
      <button data-testid="retry-orders" :disabled="loading || !!pendingAction || !online || DELIVERER_ID === null" @click="refresh()">重試</button>
    </div>

    <div v-if="loading && orders.length === 0" class="message">載入中……</div>

    <div v-else-if="!error && orders.length === 0" class="message">
      目前沒有接到的訂單
    </div>

    <div v-else-if="orders.length">
      <div
        v-for="order in orders"
        :key="key(order)"
        class="order"
        data-testid="order-card"
        :data-order-key="key(order)"
        :data-order-state="order.state"
        :aria-busy="pendingAction === key(order)"
      >
        <div class="order-title">
          <strong>買家 #{{ order.buyer_id }}</strong>
          <span class="state" data-testid="order-state">{{ stateText[order.state] }}</span>
        </div>

        <p class="time">下單時間：{{ order.timestamp }}</p>
        <p data-testid="delivery-address">送餐地址：{{ order.address }}</p>
        <p v-if="order.state === 'processing'" data-testid="arrival-time">預計 {{ arrivalTime(order.timestamp, order.address) }} 送達</p>
        <p data-testid="delivery-fee">外送費（你的收入）：NT$ {{ deliveryFee(order.address) }}</p>

        <div v-for="(item, index) in order.items" :key="index">
          <div class="item">
            <span>{{ item.name }} × {{ item.quantity }}（{{ item.restaurant }}）</span>
            <span>NT$ {{ item.price * item.quantity }}</span>
          </div>
          <p v-if="item.note" class="note">備註：{{ item.note }}</p>
        </div>

        <div class="bottom">
          <span class="total">總金額：NT$ {{ order.total }}</span>

          <div v-if="order.state === 'processing'" class="actions">
            <button
              :disabled="blocked"
              data-testid="abandon-order"
              @click="changeOrder(order, 'abandon', '確定要放棄這筆訂單嗎？')"
            >
              棄單
            </button>
          </div>
        </div>

        <p v-if="order.state === 'processing'" class="note">送到後請掃描買家的 QR code，在上方「結算訂單」完成這筆訂單。</p>
        <OrderChat v-if="order.state === 'processing'" :other-id="order.buyer_id" other-label="買家" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.page {
  max-width: 800px;
  margin: 0 auto;
  padding: 20px;
  color: #333;
  overflow-wrap: anywhere;
}

h1 {
  text-align: center;
}

.account {
  text-align: center;
  color: #888;
}

a {
  color: #333;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.notice {
  padding: 10px;
  background: #eee;
  border-radius: 5px;
}

.message {
  text-align: center;
  color: #888;
  padding: 30px;
}

.order {
  background: white;
  padding: 20px;
  border: 1px solid #ddd;
  border-radius: 10px;
  margin-bottom: 15px;
}

.order-title {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  border-bottom: 1px solid #ddd;
  padding-bottom: 10px;
}

.state {
  font-weight: bold;
}

.time {
  color: #888;
}

.item {
  display: flex;
  justify-content: space-between;
  padding: 5px 0;
}

.note {
  margin: 0 0 5px;
  color: #888;
  font-size: 14px;
}

.bottom {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-top: 1px solid #ddd;
  margin-top: 10px;
  padding-top: 15px;
}

.total {
  font-size: 18px;
  font-weight: bold;
}

.actions {
  display: flex;
  gap: 10px;
}

button {
  border: none;
  border-radius: 5px;
  padding: 8px 12px;
  cursor: pointer;
  background: #ddd;
}

.primary {
  background: #333;
  color: white;
  padding: 10px 20px;
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.refresh-status {
  color: #666;
  font-size: 14px;
}

.pay {
  background: white;
  padding: 15px 20px;
  border: 1px solid #ddd;
  border-radius: 10px;
  margin-bottom: 15px;
}

.pay h2 {
  margin: 0 0 5px;
  font-size: 18px;
}

.pay-form {
  display: flex;
  gap: 10px;
}

.pay-form input {
  flex: 1;
  padding: 8px;
  border: 1px solid #ccc;
  border-radius: 5px;
  font: inherit;
}

.pay-form button {
  white-space: nowrap;
}

.error {
  background: #fff1e8;
}

@media (max-width: 520px) {
  .page { padding: 12px; }
  .order { padding: 14px; }
  .bottom { flex-wrap: wrap; gap: 12px; }
  .order-title, .item { gap: 12px; }
}
</style>
