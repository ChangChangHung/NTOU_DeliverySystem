<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { currentUser, loginUrl } from '../lib/auth'
import { callApi } from '../lib/api'

interface Restaurant {
  restaurant_id: number
  restaurant_name: string
  restaurant_address: string
}

interface Review {
  restaurant_id: number
  user_id: number
  timestamp: string
  stars: number
  comment: string | null
}

// 有傳 restaurantId 就只顯示那間餐廳（例如放在菜單頁），沒傳就顯示全部餐廳
const props = defineProps<{ restaurantId?: number }>()

const restaurants = ref<Restaurant[]>([])
const reviews = ref<Review[]>([])

const loading = ref(true)
const error = ref('')

// 留評價（只在菜單頁顯示，要先登入）
const user = currentUser()
const stars = ref(5)
const comment = ref('')
const sending = ref(false)
const sendError = ref('')
const sendNotice = ref('')

const shownRestaurants = computed(() => {
  if (props.restaurantId === undefined) return restaurants.value
  return restaurants.value.filter(r => r.restaurant_id === props.restaurantId)
})

// 某間餐廳的評價，新的排前面
function reviewsOf(restaurantId: number) {
  return reviews.value
    .filter(review => review.restaurant_id === restaurantId)
    .sort((a, b) => b.timestamp.localeCompare(a.timestamp))
}

// 平均星等，取到小數點後一位
function averageStars(restaurantId: number) {
  const list = reviewsOf(restaurantId)
  const sum = list.reduce((total, review) => total + review.stars, 0)
  return Math.round((sum / list.length) * 10) / 10
}

function starText(stars: number) {
  const full = Math.round(stars)
  return '★'.repeat(full) + '☆'.repeat(5 - full)
}

async function loadReviews() {
  loading.value = true
  error.value = ''

  try {
    const restaurantResponse = await fetch('/api/view_all_restaurants')
    if (!restaurantResponse.ok) throw new Error('無法取得餐廳')
    restaurants.value = await restaurantResponse.json()

    // 後端改成一次查一間餐廳的評價
    const list: Review[] = []
    for (const restaurant of shownRestaurants.value) {
      const result = await callApi('view_restaurants_reviews', { restaurant_id: restaurant.restaurant_id })
      for (const review of result.reviews) {
        list.push({ ...review, restaurant_id: restaurant.restaurant_id })
      }
    }
    reviews.value = list
  } catch {
    error.value = '無法連接後端，請確認 Python 伺服器是否啟動。'
  } finally {
    loading.value = false
  }
}

async function sendReview() {
  if (props.restaurantId === undefined || sending.value) return
  sending.value = true
  sendError.value = ''
  sendNotice.value = ''

  try {
    await callApi('new_restaurants_reviews', {
      restaurants_id: props.restaurantId,
      stars: stars.value,
      comment: comment.value.trim() || null,
    })
    comment.value = ''
    sendNotice.value = '謝謝你的評價！'
    await loadReviews()
  } catch (e) {
    sendError.value = e instanceof Error ? e.message : '評價沒有送出，請稍後再試。'
  } finally {
    sending.value = false
  }
}

onMounted(loadReviews)
// 在菜單頁換到別間餐廳時重新查詢
watch(() => props.restaurantId, loadReviews)
</script>

<template>
  <div class="reviews">
    <template v-if="restaurantId === undefined">
      <h1>餐廳評價</h1>
      <p><a href="/">← 回點餐頁</a></p>
    </template>

    <div v-if="loading" class="message">載入中……</div>

    <div v-else-if="error" class="message">{{ error }}</div>

    <div v-else-if="shownRestaurants.length === 0" class="message">
      目前沒有餐廳
    </div>

    <div v-else>
      <div
        v-for="restaurant in shownRestaurants"
        :key="restaurant.restaurant_id"
        class="restaurant"
        data-testid="restaurant-reviews"
      >
        <div class="restaurant-title">
          <strong>{{ restaurant.restaurant_name }}</strong>

          <span v-if="reviewsOf(restaurant.restaurant_id).length" data-testid="average-stars">
            {{ starText(averageStars(restaurant.restaurant_id)) }}
            {{ averageStars(restaurant.restaurant_id) }}（{{ reviewsOf(restaurant.restaurant_id).length }} 則評價）
          </span>
          <span v-else class="empty">還沒有評價</span>
        </div>

        <div
          v-for="(review, index) in reviewsOf(restaurant.restaurant_id)"
          :key="index"
          class="review"
        >
          <div class="review-title">
            <span>{{ starText(review.stars) }}</span>
            <span class="time">{{ review.timestamp.replace('T', ' ') }}</span>
          </div>
          <p v-if="review.comment" class="comment">{{ review.comment }}</p>
        </div>

        <form v-if="restaurantId !== undefined" class="review-form" data-testid="review-form" @submit.prevent="sendReview">
          <template v-if="user">
            <label for="review-stars">留下評價</label>
            <select id="review-stars" v-model="stars" data-testid="review-stars">
              <option v-for="value in [5, 4, 3, 2, 1]" :key="value" :value="value">{{ starText(value) }}（{{ value }} 星）</option>
            </select>
            <textarea v-model="comment" data-testid="review-comment" maxlength="500" rows="2" placeholder="想說的話（最多 500 字，可以不填）" />
            <button type="submit" data-testid="review-submit" :disabled="sending">{{ sending ? '送出中……' : '送出評價' }}</button>
            <p v-if="sendNotice" class="send-notice" role="status">{{ sendNotice }}</p>
            <p v-if="sendError" class="send-error" role="alert">{{ sendError }}</p>
          </template>
          <p v-else class="empty"><a :href="loginUrl()">登入</a>後就能留下評價</p>
        </form>
      </div>
    </div>
  </div>
</template>

<style scoped>
.reviews {
  max-width: 800px;
  margin: 0 auto;
  padding: 20px;
  color: #333;
  overflow-wrap: anywhere;
}

h1 {
  text-align: center;
}

a {
  color: #333;
}

.message {
  text-align: center;
  color: #888;
  padding: 30px;
}

.restaurant {
  background: white;
  padding: 20px;
  border: 1px solid #ddd;
  border-radius: 10px;
  margin-bottom: 15px;
}

.restaurant-title {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 10px;
  border-bottom: 1px solid #ddd;
  padding-bottom: 10px;
}

.empty,
.time {
  color: #888;
}

.review {
  padding: 10px 0;
  border-bottom: 1px solid #eee;
}

.review:last-child {
  border-bottom: none;
}

.review-title {
  display: flex;
  justify-content: space-between;
}

.comment {
  margin: 5px 0 0;
}

.review-form {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid #ddd;
}

.review-form select,
.review-form textarea {
  padding: 8px;
  border: 1px solid #ccc;
  border-radius: 5px;
  font: inherit;
}

.review-form button {
  align-self: flex-start;
  border: none;
  border-radius: 5px;
  padding: 8px 16px;
  cursor: pointer;
  background: #333;
  color: white;
}

.review-form button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.send-notice {
  color: #215c36;
}

.send-error {
  color: #992e25;
}
</style>
