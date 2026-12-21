// 預估送達時間與外送費（IT3-02、IT3-03）
//
// 送餐地址是買家自己輸入的文字，所以看地址裡有沒有海大的地點名稱，
// 找出從校門口走過去大約幾公尺，再換算成送達時間。
// 距離都是大約值，之後要調整直接改下面這張表就好。
//
// 計算方式：
//   距離：地址裡有表中的地點就用那個距離，都沒有就當 500 公尺
//         （同時有兩個地點時，以表中排在前面的為準）
//   送達分鐘數 = 15 + ⌈距離 ÷ 80⌉（買餐 15 分鐘＋走路時間，每分鐘走 80 公尺，無條件進位）
//   預計送達時間 = 下單時間 + 送達分鐘數
//   外送費：一律 10 元（和後端結算的金額一樣）
//   例：海大夢泉廣場 → 300 公尺 → 15 + ⌈3.75⌉ = 19 分鐘、外送費 10 元

interface Place {
  keyword: string
  meters: number
}

const PLACES: Place[] = [
  { keyword: '行政大樓', meters: 200 },
  { keyword: '夢泉', meters: 300 },
  { keyword: '第一餐廳', meters: 350 },
  { keyword: '圖書館', meters: 400 },
  { keyword: '電機', meters: 500 },
  { keyword: '體育館', meters: 600 },
  { keyword: '宿舍', meters: 800 },
]

// 地址裡找不到上面的地點時，當作 500 公尺
const DEFAULT_METERS = 500

// 外送員去餐廳買餐、等餐大約 15 分鐘
const PREPARE_MINUTES = 15

// 走路速度：每分鐘大約 80 公尺
const METERS_PER_MINUTE = 80

export function deliveryMeters(address: string) {
  const place = PLACES.find(p => address.includes(p.keyword))
  return place ? place.meters : DEFAULT_METERS
}

// 預估要幾分鐘送達
export function deliveryMinutes(address: string) {
  return PREPARE_MINUTES + Math.ceil(deliveryMeters(address) / METERS_PER_MINUTE)
}

// 外送費一律 10 元，要和後端 get_orders_cost、delivery_payment 算的一樣
// （address 先保留，之後如果改回依距離收費，呼叫的地方不用改）
export const DELIVERY_FEE = 10

export function deliveryFee(address: string) {
  return DELIVERY_FEE
}

// 下單時間加上預估分鐘數，算出幾點幾分送達，例如 "12:45"
export function arrivalTime(timestamp: string, address: string) {
  const time = new Date(timestamp.replace(' ', 'T'))
  time.setMinutes(time.getMinutes() + deliveryMinutes(address))
  return time.toTimeString().slice(0, 5)
}
