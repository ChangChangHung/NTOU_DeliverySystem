<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ApiError, callApi } from '../lib/api'
import { currentUser } from '../lib/auth'

interface Restaurant {
  restaurant_id: number
  restaurant_name: string
  restaurant_address: string
}

interface Meal {
  meal_id: number
  meal_name: string
  restaurant_id: number
  price: number
}

interface User {
  user_id: number
  user_name: string
  user_state: string
}

interface OrderStamp {
  buyer_id: number | string
  timestamp: string
}

// 管理區：只有管理員能用（後端會檢查 token）
const emit = defineEmits<{ changed: [] }>()
const me = currentUser()

const isAdmin = ref(false)
const loading = ref(false)
const error = ref('')
const message = ref('')

const restaurants = ref<Restaurant[]>([])
const meals = ref<Meal[]>([])
const users = ref<User[]>([])
const orders = ref<OrderStamp[]>([])

// 表單
const moneyUserId = ref<number | null>(null)
const moneyAmount = ref('')
const restaurantName = ref('')
const restaurantAddress = ref('')
const mealName = ref('')
const mealRestaurantId = ref<number | null>(null)
const mealPrice = ref('')

async function loadAll() {
  if (!me) return
  loading.value = true

  try {
    // 不是管理員的話，這支 API 會回 403
    users.value = await callApi('view_all_users')
    isAdmin.value = true
    restaurants.value = await callApi('view_all_restaurants')
    meals.value = await callApi('view_all_meals')
    orders.value = await callApi('view_order_by_stamp')
  } catch (e) {
    isAdmin.value = false
    error.value = e instanceof ApiError && e.status === 403
      ? '目前登入的帳號不是管理員。'
      : e instanceof Error ? e.message : '無法取得資料。'
  } finally {
    loading.value = false
  }
}

// 執行管理動作：成功就顯示訊息並重新載入；失敗就顯示後端回傳的原因（例如「餐廳仍有餐點，無法刪除」）
async function run(action: () => Promise<void>, success: string) {
  message.value = ''
  error.value = ''

  try {
    await action()
    message.value = success
    await loadAll()
    emit('changed')
  } catch (e) {
    error.value = e instanceof Error ? e.message : '操作失敗，請稍後再試。'
  }
}

function restaurantNameOf(restaurantId: number) {
  return restaurants.value.find(r => r.restaurant_id === restaurantId)?.restaurant_name ?? `餐廳 #${restaurantId}`
}

function addMoney() {
  void run(async () => {
    await callApi('add_money', { user_id: moneyUserId.value, amount: moneyAmount.value })
    moneyAmount.value = ''
  }, '儲值成功。')
}

function addRestaurant() {
  void run(async () => {
    await callApi('add_new_restaurant', { restaurant_name: restaurantName.value, restaurant_address: restaurantAddress.value })
    restaurantName.value = ''
    restaurantAddress.value = ''
  }, '已新增餐廳。')
}

function addMeal() {
  void run(async () => {
    await callApi('add_new_meal', { meal_name: mealName.value, restaurant_id: mealRestaurantId.value, price: mealPrice.value })
    mealName.value = ''
    mealPrice.value = ''
  }, '已新增餐點。')
}

function deleteRestaurant(restaurant: Restaurant) {
  if (!window.confirm(`確定要刪除「${restaurant.restaurant_name}」嗎？刪除後大家都看不到這間餐廳。`)) return
  void run(async () => {
    await callApi('delete_restaurant', { restaurant_id: restaurant.restaurant_id }, 'DELETE')
  }, `已刪除「${restaurant.restaurant_name}」。`)
}

function deleteMeal(meal: Meal) {
  if (!window.confirm(`確定要刪除「${meal.meal_name}」嗎？`)) return
  void run(async () => {
    await callApi('delete_meal', { meal_id: meal.meal_id }, 'DELETE')
  }, `已刪除「${meal.meal_name}」。`)
}

function deleteUser(user: User) {
  if (!window.confirm(`確定要刪除使用者「${user.user_name}」嗎？他的錢包和聊天紀錄也會一起刪除。`)) return
  void run(async () => {
    await callApi('delete_user', { user_id: user.user_id }, 'DELETE')
  }, `已刪除使用者「${user.user_name}」。`)
}

function deleteOrder(order: OrderStamp) {
  if (!window.confirm(`確定要刪除買家 #${order.buyer_id} 在 ${order.timestamp} 的訂單嗎？`)) return
  void run(async () => {
    await callApi('delete_order', { buyer_id: order.buyer_id, timestamp: order.timestamp }, 'DELETE')
  }, '已刪除訂單。')
}

onMounted(loadAll)
</script>

<template>
  <div class="manage" data-testid="admin-manage">
    <h2>管理區</h2>

    <p v-if="!me" class="empty">請先用管理員帳號登入。</p>
    <p v-else-if="loading && !isAdmin" class="empty">載入中……</p>

    <p v-if="message" class="notice" role="status" data-testid="manage-message">{{ message }}</p>
    <p v-if="error" class="notice error" role="alert" data-testid="manage-error">{{ error }}</p>

    <template v-if="isAdmin">
      <section class="card">
        <h3>錢包儲值</h3>
        <form class="row" @submit.prevent="addMoney">
          <select v-model="moneyUserId" data-testid="money-user" required>
            <option :value="null" disabled>選擇使用者</option>
            <option v-for="user in users" :key="user.user_id" :value="user.user_id">#{{ user.user_id }} {{ user.user_name }}</option>
          </select>
          <input v-model="moneyAmount" data-testid="money-amount" type="number" min="0.01" max="100000" step="0.01" placeholder="金額（單次最多 100000）" required />
          <button type="submit" data-testid="money-submit">儲值</button>
        </form>
      </section>

      <section class="card">
        <h3>餐廳（{{ restaurants.length }} 間）</h3>
        <div v-for="restaurant in restaurants" :key="restaurant.restaurant_id" class="item" data-testid="manage-restaurant">
          <span>{{ restaurant.restaurant_name }}（{{ restaurant.restaurant_address }}）</span>
          <button type="button" @click="deleteRestaurant(restaurant)">刪除</button>
        </div>
        <form class="row" @submit.prevent="addRestaurant">
          <input v-model="restaurantName" data-testid="restaurant-name" maxlength="40" placeholder="餐廳名稱" required />
          <input v-model="restaurantAddress" data-testid="restaurant-address" maxlength="80" placeholder="餐廳地址" required />
          <button type="submit" data-testid="restaurant-submit">新增餐廳</button>
        </form>
      </section>

      <section class="card">
        <h3>餐點（{{ meals.length }} 種）</h3>
        <div v-for="meal in meals" :key="meal.meal_id" class="item" data-testid="manage-meal">
          <span>{{ meal.meal_name }}・{{ restaurantNameOf(meal.restaurant_id) }}・NT$ {{ meal.price }}</span>
          <button type="button" @click="deleteMeal(meal)">刪除</button>
        </div>
        <form class="row" @submit.prevent="addMeal">
          <input v-model="mealName" data-testid="meal-name" maxlength="40" placeholder="餐點名稱" required />
          <select v-model="mealRestaurantId" data-testid="meal-restaurant" required>
            <option :value="null" disabled>選擇餐廳</option>
            <option v-for="restaurant in restaurants" :key="restaurant.restaurant_id" :value="restaurant.restaurant_id">
              {{ restaurant.restaurant_name }}
            </option>
          </select>
          <input v-model="mealPrice" data-testid="meal-price" type="number" min="1" max="100000" placeholder="價格" required />
          <button type="submit" data-testid="meal-submit">新增餐點</button>
        </form>
      </section>

      <section class="card">
        <h3>使用者（{{ users.length }} 位）</h3>
        <div v-for="user in users" :key="user.user_id" class="item" data-testid="manage-user">
          <span>#{{ user.user_id }} {{ user.user_name }}</span>
          <button type="button" :disabled="user.user_id === me?.user_id" @click="deleteUser(user)">刪除</button>
        </div>
      </section>

      <section class="card">
        <h3>訂單（{{ orders.length }} 筆）</h3>
        <p v-if="orders.length === 0" class="empty">目前沒有訂單</p>
        <div v-for="order in orders" :key="`${order.buyer_id}/${order.timestamp}`" class="item" data-testid="manage-order">
          <span>買家 #{{ order.buyer_id }}・{{ order.timestamp }}</span>
          <button type="button" @click="deleteOrder(order)">刪除</button>
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
h2 {
  margin: 30px 0 15px;
  font-size: 20px;
}

h3 {
  margin: 0 0 10px;
  font-size: 16px;
}

.card {
  background: white;
  padding: 20px;
  border: 1px solid #ddd;
  border-radius: 10px;
  margin-bottom: 15px;
}

.item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding: 5px 0;
  border-bottom: 1px solid #eee;
}

.row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}

.row input,
.row select {
  flex: 1;
  min-width: 120px;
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

.empty {
  color: #888;
}

button {
  border: none;
  border-radius: 5px;
  padding: 8px 12px;
  cursor: pointer;
  background: #ddd;
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}
</style>
