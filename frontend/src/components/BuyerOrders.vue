<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import QRCode from 'qrcode'
import { stateText, useOrderTracking, type TrackedOrder } from '../lib/orderTracking'
import { arrivalTime, deliveryFee, deliveryMinutes } from '../lib/deliveryEstimate'
import { currentUser } from '../lib/auth'
import { callApi, orderCost, orderDeadline, walletBalance } from '../lib/api'
import AccountBar from './AccountBar.vue'
import OrderChat from './OrderChat.vue'

// 買家就是目前登入的帳號
const BUYER_ID = currentUser()?.user_id ?? null
const { orders, loading, error, notice, pendingAction, lastUpdated, online, blocked, loadOrders, changeOrder, key } = useOrderTracking('buyer', BUYER_ID)

const balance = ref('')
// 每筆訂單的總價、時限、QR code，用訂單的 key 存起來，不用每次都重查
const costs = ref<Record<string, number>>({})
const deadlines = ref<Record<string, string | null>>({})
const qrImages = ref<Record<string, string>>({})
const qrTokens = ref<Record<string, string>>({})
const qrError = ref('')

async function loadWallet() {
  if (BUYER_ID === null) return
  try {
    balance.value = await walletBalance()
  } catch {
    balance.value = ''
  }
}

async function loadExtras(list: TrackedOrder[]) {
  for (const order of list) {
    const orderKey = key(order)

    // 總價用後端算的（含外送費），查不到就顯示前端算的
    if (!order.deliveryMissing && costs.value[orderKey] === undefined) {
      try {
        costs.value[orderKey] = await orderCost(order.timestamp)
      } catch {
        // 保留前端算的金額
      }
    }

    // 還在等人接的訂單才顯示時限
    if (order.state === 'pending' && deadlines.value[orderKey] === undefined) {
      try {
        deadlines.value[orderKey] = await orderDeadline(order.buyer_id, order.timestamp)
      } catch {
        // 查不到就不顯示
      }
    }
  }
}

// 出示 QR code：內容是外送員的結算頁網址，外送員用手機相機掃描就會打開
async function showQrCode(order: TrackedOrder) {
  qrError.value = ''
  try {
    const result = await callApi('get_order_QRcode', { timestamp: order.timestamp })
    const token: string = result.qr_code.qr_token
    const url = `${window.location.origin}/deliverer-orders.html?qr=${encodeURIComponent(token)}`
    qrTokens.value[key(order)] = token
    qrImages.value[key(order)] = await QRCode.toDataURL(url, { width: 220 })
  } catch (e) {
    qrError.value = e instanceof Error ? e.message : '無法取得 QR code，請稍後再試。'
  }
}

function refresh() {
  void loadOrders()
  void loadWallet()
}

watch(orders, list => { void loadExtras(list) })
onMounted(loadWallet)
</script>

<template>
  <div class="page">
    <h1>我的訂單</h1>
    <AccountBar />
    <p v-if="balance" class="account" data-testid="wallet-balance">錢包餘額：NT$ {{ balance }}（不夠時請找管理員儲值）</p>
    <p><a href="/">← 回點餐頁</a></p>

    <div class="toolbar">
      <span>共 {{ orders.length }} 筆</span>
      <button data-testid="refresh-orders" :disabled="loading || !!pendingAction || !online || BUYER_ID === null" @click="refresh()">{{ loading ? "更新中……" : "重新整理" }}</button>
    </div>

    <p class="refresh-status" data-testid="refresh-status">{{ lastUpdated ? `上次更新：${lastUpdated}；每 15 秒自動更新` : '每 15 秒自動更新' }}</p>
    <p v-if="notice" class="notice" role="status" data-testid="action-notice">{{ notice }}</p>
    <p v-if="qrError" class="notice error" role="alert" data-testid="qrcode-error">{{ qrError }}</p>
    <p v-if="pendingAction" class="notice" role="status">正在處理訂單，請稍候……</p>
    <div v-if="error" class="notice error" role="alert" data-testid="orders-error">
      <p>{{ error }}</p>
      <p v-if="orders.length">下方保留上次查詢結果，更新成功後才能繼續操作。</p>
      <button data-testid="retry-orders" :disabled="loading || !!pendingAction || !online || BUYER_ID === null" @click="refresh()">重試</button>
    </div>

    <div v-if="loading && orders.length === 0" class="message">載入中……</div>

    <div v-else-if="!error && orders.length === 0" class="message">
      目前沒有訂單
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
          <strong>{{ order.timestamp }}</strong>
          <span class="state" data-testid="order-state">{{ stateText[order.state] }}</span>
        </div>

        <p data-testid="delivery-address">送餐地址：{{ order.address }}</p>
        <p v-if="order.deliverer_id">外送員：#{{ order.deliverer_id }}</p>
        <p v-if="!order.deliveryMissing && (order.state === 'pending' || order.state === 'processing')" data-testid="arrival-time">
          預計 {{ arrivalTime(order.timestamp, order.address) }} 送達（約 {{ deliveryMinutes(order.address) }} 分鐘）
        </p>
        <p v-if="order.state === 'pending' && deadlines[key(order)]" data-testid="order-deadline">
          時限：{{ deadlines[key(order)] }} 前沒人接就取消
        </p>

        <div v-for="(item, index) in order.items" :key="index">
          <div class="item">
            <span>{{ item.name }} × {{ item.quantity }}（{{ item.restaurant }}）</span>
            <span>NT$ {{ item.price * item.quantity }}</span>
          </div>
          <p v-if="item.note" class="note">備註：{{ item.note }}</p>
        </div>

        <div v-if="!order.deliveryMissing" class="item" data-testid="delivery-fee">
          <span>外送費</span>
          <span>NT$ {{ deliveryFee(order.address) }}</span>
        </div>

        <div class="bottom">
          <span class="total" data-testid="order-total">總金額：NT$ {{ costs[key(order)] ?? (order.deliveryMissing ? order.total : order.total + deliveryFee(order.address)) }}</span>

          <button
            v-if="order.state === 'pending'"
            :disabled="blocked"
            data-testid="cancel-order"
            @click="changeOrder(order, 'cancel', '確定要取消這筆訂單嗎？')"
          >
            取消訂單
          </button>

          <button
            v-if="order.state === 'processing'"
            :disabled="blocked"
            data-testid="show-qrcode"
            class="primary"
            @click="showQrCode(order)"
          >
            出示 QR code
          </button>
        </div>

        <div v-if="order.state === 'processing' && qrImages[key(order)]" class="qrcode" data-testid="qrcode">
          <img :src="qrImages[key(order)]" alt="結算用的 QR code" />
          <p>外送員送到時，請他用手機掃描這個 QR code 結算（會從你的錢包扣款）。</p>
          <p class="note">QR code 內容：{{ qrTokens[key(order)] }}</p>
        </div>

        <OrderChat v-if="order.state === 'processing' && order.deliverer_id" :other-id="order.deliverer_id" other-label="外送員" />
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

.qrcode {
  margin-top: 15px;
  text-align: center;
}

.qrcode img {
  width: 220px;
  height: 220px;
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.refresh-status {
  color: #666;
  font-size: 14px;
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
