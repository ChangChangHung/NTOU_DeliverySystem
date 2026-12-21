<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import AccountBar from './AccountBar.vue'
import AdminManage from './AdminManage.vue'

interface Meal {
  meal_id: number
  meal_name: string
  restaurant_id: number
  price: number
}

interface Restaurant {
  restaurant_id: number
  restaurant_name: string
  restaurant_address: string
}

interface OrderStamp {
  buyer_id: string
  timestamp: string
}

interface OrderMeal {
  meal_id: number
  quantity: number
  order_state: string
}

interface Order {
  timestamp: string
  state: string
  meals: OrderMeal[]
}

// 長條圖的一條
interface Bar {
  label: string
  value: number
}

const stateText: Record<string, string> = {
  pending: '待接單',
  processing: '外送中',
  completed: '已完成',
  cancelled: '已取消',
}

const meals = ref<Meal[]>([])
const restaurants = ref<Restaurant[]>([])
const orders = ref<Order[]>([])

const loading = ref(true)
const error = ref('')

async function loadData() {
  loading.value = true
  error.value = ''

  try {
    const mealResponse = await fetch('/api/view_all_meals')
    meals.value = await mealResponse.json()

    const restaurantResponse = await fetch('/api/view_all_restaurants')
    restaurants.value = await restaurantResponse.json()

    const stampResponse = await fetch('/api/view_order_by_stamp')
    if (!stampResponse.ok) throw new Error('無法取得訂單')

    const stamps: OrderStamp[] = await stampResponse.json()
    const result: Order[] = []

    for (const stamp of stamps) {
      const mealsOfOrderResponse = await fetch('/api/view_meals_of_order', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(stamp),
      })
      if (!mealsOfOrderResponse.ok) continue

      const orderMeals: OrderMeal[] = await mealsOfOrderResponse.json()

      result.push({
        timestamp: stamp.timestamp,
        state: orderMeals[0]!.order_state,
        meals: orderMeals,
      })
    }

    orders.value = result
  } catch {
    error.value = '無法連接後端，請確認 Python 伺服器是否啟動。'
  } finally {
    loading.value = false
  }
}

// 訂單裡沒有存當時的價格，所以都用現在菜單上的價格計算
function mealOf(mealId: number) {
  return meals.value.find(m => m.meal_id === mealId)
}

function orderTotal(order: Order) {
  return order.meals.reduce(
    (sum, item) => sum + (mealOf(item.meal_id)?.price ?? 0) * item.quantity,
    0,
  )
}

// 營業額只算已完成的訂單
const completedOrders = computed(() => orders.value.filter(o => o.state === 'completed'))

const totalRevenue = computed(() =>
  completedOrders.value.reduce((sum, order) => sum + orderTotal(order), 0),
)

// 各餐廳營業額（已完成的訂單）
const revenueByRestaurant = computed(() => {
  const sums = new Map<number, number>()

  for (const order of completedOrders.value) {
    for (const item of order.meals) {
      const meal = mealOf(item.meal_id)
      if (!meal) continue
      sums.set(meal.restaurant_id, (sums.get(meal.restaurant_id) ?? 0) + meal.price * item.quantity)
    }
  }

  return restaurants.value
    .map(r => ({ label: r.restaurant_name, value: sums.get(r.restaurant_id) ?? 0 }))
    .sort((a, b) => b.value - a.value)
})

// 熱門餐點前 5 名（賣出的份數，不算已取消的訂單）
const popularMeals = computed(() => {
  const counts = new Map<number, number>()

  for (const order of orders.value) {
    if (order.state === 'cancelled') continue
    for (const item of order.meals) {
      counts.set(item.meal_id, (counts.get(item.meal_id) ?? 0) + item.quantity)
    }
  }

  return [...counts.entries()]
    .map(([mealId, count]) => ({ label: mealOf(mealId)?.meal_name ?? `餐點 #${mealId}`, value: count }))
    .sort((a, b) => b.value - a.value)
    .slice(0, 5)
})

// 每天的訂單數（有訂單的最近 7 天）
const ordersByDay = computed(() => {
  const counts = new Map<string, number>()

  for (const order of orders.value) {
    const day = order.timestamp.slice(0, 10)
    counts.set(day, (counts.get(day) ?? 0) + 1)
  }

  return [...counts.entries()]
    .sort((a, b) => a[0].localeCompare(b[0]))
    .slice(-7)
    .map(([day, count]) => ({ label: day, value: count }))
})

// 各種狀態的訂單數
const ordersByState = computed(() =>
  Object.keys(stateText).map(state => ({
    label: stateText[state] ?? state,
    value: orders.value.filter(o => o.state === state).length,
  })),
)

const charts = computed(() => [
  { title: '各餐廳營業額（已完成的訂單）', unit: '元', bars: revenueByRestaurant.value },
  { title: '熱門餐點前 5 名（不含已取消）', unit: '份', bars: popularMeals.value },
  { title: '每日訂單數（最近 7 天）', unit: '筆', bars: ordersByDay.value },
  { title: '訂單狀態', unit: '筆', bars: ordersByState.value },
])

// 長條的長度：最大的那條是 100%
function barWidth(value: number, bars: Bar[]) {
  const max = Math.max(...bars.map(bar => bar.value))
  return max === 0 ? '0%' : `${(value / max) * 100}%`
}

onMounted(loadData)
</script>

<template>
  <div class="page">
    <h1>數據分析</h1>
    <AccountBar />
    <p><a href="/">← 回點餐頁</a></p>

    <div class="toolbar">
      <span>共 {{ orders.length }} 筆訂單</span>
      <button :disabled="loading" @click="loadData">重新整理</button>
    </div>

    <div v-if="loading && orders.length === 0" class="message">載入中……</div>

    <div v-else-if="error" class="message">{{ error }}</div>

    <div v-else>
      <div class="summary">
        <div class="summary-item" data-testid="summary-orders">
          <span>訂單總數</span>
          <strong>{{ orders.length }} 筆</strong>
        </div>
        <div class="summary-item" data-testid="summary-completed">
          <span>已完成訂單</span>
          <strong>{{ completedOrders.length }} 筆</strong>
        </div>
        <div class="summary-item" data-testid="summary-revenue">
          <span>總營業額</span>
          <strong>NT$ {{ totalRevenue }}</strong>
        </div>
      </div>

      <div v-for="chart in charts" :key="chart.title" class="chart" data-testid="chart">
        <h2>{{ chart.title }}</h2>

        <p v-if="chart.bars.length === 0" class="empty">還沒有資料</p>

        <div v-for="bar in chart.bars" :key="bar.label" class="bar-row" data-testid="bar-row">
          <span class="bar-label">{{ bar.label }}</span>
          <div class="bar-track">
            <div class="bar" :style="{ width: barWidth(bar.value, chart.bars) }"></div>
          </div>
          <span class="bar-value">{{ bar.value }} {{ chart.unit }}</span>
        </div>
      </div>
    </div>

    <!-- 管理區改完資料後，上面的數據也一起更新 -->
    <AdminManage @changed="loadData" />
  </div>
</template>

<style scoped>
.page {
  max-width: 800px;
  margin: 0 auto;
  padding: 20px;
  color: #333;
}

h1 {
  text-align: center;
}

h2 {
  margin: 0 0 15px;
  font-size: 18px;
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

.message,
.empty {
  text-align: center;
  color: #888;
}

.message {
  padding: 30px;
}

.summary {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  margin-bottom: 15px;
}

.summary-item,
.chart {
  background: white;
  padding: 20px;
  border: 1px solid #ddd;
  border-radius: 10px;
}

.summary-item {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.summary-item span {
  color: #888;
}

.summary-item strong {
  font-size: 20px;
}

.chart {
  margin-bottom: 15px;
}

.bar-row {
  display: grid;
  grid-template-columns: 160px 1fr 80px;
  align-items: center;
  gap: 10px;
  padding: 5px 0;
}

.bar-label {
  overflow-wrap: anywhere;
}

.bar-track {
  height: 16px;
  background: #eee;
  border-radius: 4px;
}

.bar {
  height: 100%;
  background: #333;
  border-radius: 4px;
}

.bar-value {
  text-align: right;
}

button {
  border: none;
  border-radius: 5px;
  padding: 8px 12px;
  cursor: pointer;
  background: #ddd;
}

@media (max-width: 600px) {
  .summary {
    grid-template-columns: 1fr;
  }

  .bar-row {
    grid-template-columns: 90px 1fr 60px;
  }
}
</style>
