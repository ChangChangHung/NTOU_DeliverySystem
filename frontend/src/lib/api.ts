// 訂單頁、接單大廳、管理區共用的後端呼叫（會自動帶上登入的 token）
import { apiFetch } from './auth'

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message)
  }
}

// 呼叫 /api/...，失敗時用後端回傳的 message 或 error 當錯誤訊息
export async function callApi(path: string, body?: unknown, method = body === undefined ? 'GET' : 'POST') {
  const response = await apiFetch(`/api/${path}`, {
    method,
    headers: body === undefined ? {} : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  const result = await response.json().catch(() => null)

  if (!response.ok) {
    throw new ApiError(result?.message ?? result?.error ?? `伺服器回應錯誤（${response.status}）`, response.status)
  }
  return result
}

// 目前登入帳號的錢包餘額，例如 "290.00"
export async function walletBalance(): Promise<string> {
  const result = await callApi('view_wallet')
  return result.wallet.balance
}

// 後端算的訂單總價（含外送費），只有買家本人能查
export async function orderCost(timestamp: string): Promise<number> {
  const result = await callApi('get_orders_cost', { timestamp })
  return Number(result.order.total_cost)
}

// 訂單時限，例如 "2026-12-20 20:11:10"；沒有設定時回傳 null
export async function orderDeadline(buyerId: number | string, timestamp: string): Promise<string | null> {
  try {
    const result = await callApi('view_order_deadline', { buyer_id: buyerId, timestamp })
    return result.order_deadline.deadline
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) return null
    throw e
  }
}
