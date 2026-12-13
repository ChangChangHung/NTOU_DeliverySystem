---
title: 資料庫操作說明
tags: [資料庫]

---

#  資料庫操作說明

### 說明
透過對網址發送HTTP請求、JSON物件操作資料庫。
網址: `https://api.deliverysystembackendntouse11511.dpdns.org/`

- 所有API都是在此連結後附加對應的路徑: `https://臨時網域名稱/api`
例: `https://臨時網域名稱/api/add_user`是新增使用者API
- 有些HTTP請求類型不同(GET、POST、DELETE等)，請留意區別
- 伺服器回傳一律為JSON格式
- 若伺服器回傳的不是JSON，則代表程式有錯，請再另外告知

使用者登入管理 :
透過登入api輸入對應的使用者名稱和密碼後，會取得一組代表該使用者的token。
- Access Token : 時效1小時。一般需要使用者登入功能，請使用此api。
- Refresh Token : 時效30天。當access token過期時，透過此token使用對應的api來取得新的access token。

Headers 欄位:
```
content-type : application/json
Authorization : Bearer <token>
```

- `<token>`為從特定api取得。
例:`eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTc5NTUzMjQ3MywianRpIjoiZGE3ODY2NjItMzJhNi00ZjQ1LWJhYWEtM2Q4ODU1Y2Y0ZWEwIiwidHlwZSI6InJlZnJlc2giLCJzdWIiOiIxNCIsIm5iZiI6MTc5NTUzMjQ3MywiY3NyZiI6IjE2YjA1YzU1LThjN2QtNDY4My1iY2YzLThlMWE3MzcwYjg2OSIsImV4cCI6MTc5ODEyNDQ3M30.NZAJONC2jquccFQZndOc15vJL9RN6tfLSqqbfDHQSNA`

api權限管理分為兩種:
1. 需要使用者登入 (一般使用者 token)
2. 需要管理員登入 (管理員 token)

預設管理員帳號: 
```
名稱 : admin
密碼 : admin
```

# API

## 餐廳
### -- 查詢所有餐廳
- GET
- 路徑: `/api/view_all_restaurants`
- 回傳多筆`Restaurants`欄位資料
- 回傳範例:
```JSON=
[
    {
        "restaurant_address": "202基隆市中正區港通里信一路177號",
        "restaurant_id": 2,
        "restaurant_name": "麥當勞-基隆信一餐廳"
    },
    {
        "restaurant_address": "202基隆市中正區海濱里北寧路9之1號",
        "restaurant_id": 3,
        "restaurant_name": "北寧早餐店"
    }
]
```
### -- 新增餐廳
- POST
- 路徑: `/api/add_new_restaurant`
- ! 需要 管理者 **access token**
- 傳送到伺服器的JSON必須包含:
```JSON=
{
    "restaurant_name":"餐廳名稱(不可重複)",
    "restaurant_address":"餐廳地址"
}
```
### -- 刪除餐廳
- DELETE
- 路徑: `/api/delete_restaurant`
- ! 需要 管理者 **access token**
- 傳送到伺服器的JSON必須包含: 
```JSON=
{
    "restaurant_id":"餐廳id(正整數)"
}
```
- 伺服器回傳JSON，顯示刪除成功。
## 餐廳評論
### -- 新增餐廳評論
- POST
- 路徑: `/api/new_restaurants_reviews`
- ! 需要 一般使用者 **access token**
- 傳送到伺服器的JSON必須包含:
```JSON=
{
    "restaurants_id":"餐廳id",
    "stars":"星數(整數1~5)",
    "comment":"評論(字串)"
}
```
### -- 瀏覽所有餐廳評論
- GET
- 路徑: `/api/view_all_restaurants_reviews`
- 回傳JSON範例:
```JSON=
{
    "success": true,
    "message": "取得所有餐廳評論成功",
    "reviews": [
        {
            "restaurants_id": 1,
            "user_id": 2,
            "timestamp": "2026-11-13T12:30:00",
            "stars": 5,
            "comment": "餐點很好吃，服務也很好！"
        },
        {
            "restaurants_id": 1,
            "user_id": 3,
            "timestamp": "2026-11-13T13:00:00",
            "stars": 4,
            "comment": "整體不錯，價格稍微偏高。"
        }
    ]
}
```
- 伺服器回傳JSON，顯示成功新增的餐點資料。
## 餐點
### -- 查詢所有餐點
- GET
- 路徑: `/api/view_all_meals`
- 回傳多筆`Meals`欄位資料
- 回傳範例:
```JSON=
[
    {
        "meal_id": 3,
        "meal_name": "麥香雞堡",
        "price": 50,
        "restaurant_id": 3
    },
    {
        "meal_id": 4,
        "meal_name": "燻雞堡",
        "price": 50,
        "restaurant_id": 3
    },
    {
        "meal_id": 5,
        "meal_name": "里肌豬排堡",
        "price": 60,
        "restaurant_id": 3
    }
]
```
### -- 新增餐點
- POST
- 路徑: `/api/add_new_meal`
- ! 需要 管理者 **access token**
- 傳送到伺服器的JSON必須包含:
```JSON=
{
    "meal_name":"餐點名稱",
    "restaurant_id":"餐廳id(正整數)",
    "price":"價格(正整數)"
}
```
- 伺服器回傳JSON，顯示成功新增的餐點資料。
### -- 刪除餐點
- DELETE
- 路徑: `/api/delete_meal`
- ! 需要 管理者 **access token**
- 傳送到伺服器的JSON必須包含: 
```JSON=
{
    "meal_id":"餐點id(正整數)"
}
```
- 伺服器回傳JSON，顯示刪除成功。
### -- 查詢某餐廳所有餐點
- POST
- 路徑: `/api/view_meals_of_restaurant`
- 傳送到伺服器的JSON必須包含: 
```JSON=
{
    "restaurant_name":"餐廳名稱"
}
```
## 使用者帳號、登入相關
### -- 新增使用者
- POST
- 路徑: `/api/add_new_user`
- 傳送到伺服器的JSON必須包含:
```JSON=
{
    "user_name":"使用者名稱(不可重複)",
    "password":"密碼(需要在前端加密)"
}
```
- 伺服器回傳JSON，顯示新增成功
### -- 刪除使用者
- DELETE
- 路徑: `/api/delete_user`
- ! 需要 管理者 **access token**
- 傳送到伺服器的JSON必須包含:
```JSON=
{
    "user_id":"使用者id(正整數)"
}
```
- 伺服器回傳JSON，顯示刪除成功
### -- 查詢所有使用者資訊
- GET
- 路徑: `/api/view_all_users`
- ! 需要 管理者 **access token**
- 伺服器回傳範例:
```JSON=
[
    {
        "user_id": 13,
        "user_name": "test_user",
        "user_state": "normal"
    },
    {
        "user_id": 14,
        "user_name": "派大星",
        "user_state": "normal"
    },
    {
        "user_id": 15,
        "user_name": "海綿寶寶",
        "user_state": "normal"
    }
]
```
### -- 登入
- POST
- 路徑: `/api/verify_user`
- 傳送到伺服器的JSON必須包含:
```JSON=
{
    "user_name":"使用者名稱",
    "password":"密碼(需要在前端加密)"
}
```
- 伺服器回傳範例:
```JSON=
{
    "message": "登入成功",
    "success": true,
    "tokens": {
        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTc5NTYxODk3NiwianRpIjoiODUzN2QzNWItM2JkNy00N2I3LWExYzItZThjYjEwMmRiYzM2IiwidHlwZSI6ImFjY2VzcyIsInN1YiI6IjEzIiwibmJmIjoxNzk1NjE4OTc2LCJjc3JmIjoiOGE2NTE5ZGUtOGI1ZC00NTY5LWE0MDktZjliNGQ2NmFkZjNjIiwiZXhwIjoxNzk1NjIyNTc2fQ.pudfQS_59zMJBxsqI9UEu41pltKbLZRDkn31nZ78A1w",
        "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTc5NTYxODk3NiwianRpIjoiOTZmNDUxYzgtNjRlZS00ODZmLWI2NGItNWQ1ZTZmZWQ4Yjk3IiwidHlwZSI6InJlZnJlc2giLCJzdWIiOiIxMyIsIm5iZiI6MTc5NTYxODk3NiwiY3NyZiI6IjE0Yjg5ZWViLWEzYTctNDdmYi04ZmY2LWY5NjM3ODQxMmU2MyIsImV4cCI6MTc5ODIxMDk3Nn0.w1h0S-gm3sJ8PzskrlQn_kWTMt3DtpUsRPBiLNLYm1E"
    },
    "user": {
        "user_id": 13,
        "user_name": "test_user",
        "user_state": "normal"
    }
}
```
### -- 更新 Access Token
- POST
- 路徑: `/api/refresh_token`
- ! 需要 一般使用者 **refresh token**
### -- 登出（撤銷 Access Token）
- POST
- 路徑: `/api/logout`
- ! 需要 一般使用者 **access token**
### -- 登出（撤銷 Refresh Token）
- POST
- 路徑: `/api/logout_refresh`
- ! 需要 一般使用者 **refresh token**
## 訂單 Orders
### -- 新增訂單 Orders (pending)
- POST
- 路徑: `/api/add_new_order`
- ! 需要 一般使用者 **access token**
- 傳送到伺服器的JSON範例:
```JSON=
{
    "meals":
    [
        {
            "meal_id":"2",
            "quantity":9,
            "note":"不要酸黃瓜"
        },
        {
            "meal_id":"7",
            "quantity":2
        },
        {
            "meal_id":5,
            "quantity":1,
            "note":"多加番茄醬"
        }
    ]
}
```

- 伺服器回傳JSON，顯示成功與否

- #### 說明
    - 以數字10為例，JSON中可表示為"10"或10
    - 訂單狀態預設為`PENDING`
### -- 查看訂單 Orders (使用者id+時間)
- GET
- 路徑: `/api/view_order_by_stamp`
- 伺服器回傳範例:
```JSON=
{
    "buyer_id": "15",
    "timestamp": "2026-11-07 00:43:29"
},
{
    "buyer_id": "15",
    "timestamp": "2026-11-06 20:38:56"
},
{
    "buyer_id": "14",
    "timestamp": "2026-11-06 18:15:37"
}
```
### -- 查看訂單 Orders (同一單所有餐點)
- POST
- 路徑: `/api/view_meals_of_order`
- 傳送到伺服器的JSON範例:
```JSON=
{
    "buyer_id": "15",
    "timestamp": "2026-11-07 00:43:29"
}
```
- 伺服器回傳範例:
```JSON=
[
    {
        "buyer_id": 15,
        "meal_id": 2,
        "note": "不要酸黃瓜",
        "order_id": 6,
        "order_state": "pending",
        "quantity": 9,
        "timestamp": "2026-11-07 00:43:29"
    },
    {
        "buyer_id": 15,
        "meal_id": 7,
        "note": null,
        "order_id": 7,
        "order_state": "pending",
        "quantity": 2,
        "timestamp": "2026-11-07 00:43:29"
    },
    {
        "buyer_id": 15,
        "meal_id": 5,
        "note": "多加番茄醬",
        "order_id": 8,
        "order_state": "pending",
        "quantity": 1,
        "timestamp": "2026-11-07 00:43:29"
    }
]
```
### -- 取得使用者最近一次訂單 Orders
- GET
- 路徑: `/api/get_last_orders`
- ! 需要 一般使用者 **access token**
- access token為 **buyer_id**
- 伺服器回傳範例:
```JSON=
{
    "meals": [
        {
            "meal_id": 2,
            "meal_name": "嫩煎豬肉堡",
            "note": "我想要買一送一可以嗎",
            "order_id": 9,
            "order_state": "pending",
            "price": 50,
            "quantity": 9
        },
        {
            "meal_id": 7,
            "meal_name": "檸檬雞柳堡",
            "note": null,
            "order_id": 10,
            "order_state": "pending",
            "price": 55,
            "quantity": 2
        },
        {
            "meal_id": 5,
            "meal_name": "里肌豬排堡",
            "note": "買一送一拜託",
            "order_id": 11,
            "order_state": "pending",
            "price": 60,
            "quantity": 1
        }
    ],
    "message": "取得最近一次訂單成功",
    "success": true,
    "timestamp": "2026-11-25 00:13:10"
}
```
## 訂單 Delivery
### -- 計算訂單總價 Delivery （含外送費）
- POST
- 路徑: `/api/get_orders_cost`
- ! 需要 一般使用者 **access token**
- access token為 **buyer_id**
- 傳送到伺服器的JSON範例:
```JSON=
{
    "timestamp":"2026-11-25 00:13:10"
}
```
- 伺服器回傳JSON成功範例:
```JSON=
{
    "message": "訂單總價計算成功",
    "order": {
        "buyer_id": 14,
        "delivery_fee": 10,
        "meals_cost": 620,
        "timestamp": "2026-11-25 00:13:10",
        "total_cost": 630
    },
    "success": true
}
```
### -- 新增Delivery資料
- POST
- 路徑: `/api/add_new_delivery`
- ! 需要 一般使用者 **access token**
- access token為 **buyer_id**
- 傳送到伺服器的JSON範例:
```JSON=
{
    "timestamp": "2026-11-07 00:43:29",
    "pickup_address": "202基隆市中正區海濱里 電機資訊學院 一樓大門門口"
}
```
- 伺服器回傳JSON，顯示成功與否
### -- 查看訂單 Delivery 資料
- POST
- 路徑: `/api/view_delivery`
- 傳送到伺服器的JSON範例:
```JSON=
{
    "buyer_id": "15",
    "timestamp": "2026-11-07 00:43:29"
}
```
- 伺服器回傳JSON範例: 
```JSON=
[
    {
        "buyer_id": 15,
        "deliverer_id": null,
        "pickup_address": "202基隆市中正區海濱里 電機資訊學院 一樓大門門口",
        "timestamp": "2026-11-06 20:38:56"
    }
]
```
- #### 說明
    - 預設`deliverer_id`為`null`
### -- 取消訂單 Delivery (cancelled)
- POST
- 路徑: `/api/cancel_order`
- ! 需要 一般使用者 **access token**
- access token為 **buyer_id**
- 傳送到伺服器的JSON範例:
```JSON=
{
    "timestamp": "2026-11-07 00:43:29"
}
```
- 伺服器回傳JSON，顯示成功與否
- #### 說明
    - 將對應訂單的狀態改為`CANCELLED`
    - 狀態為`CANCELLED`、`COMPLETED`的訂單不可取消
### -- 刪除訂單 Delivery 
- DELETE
- 路徑: `/api/delete_order`
- ! 需要 管理者 **access token**
- 傳送到伺服器的JSON範例:
```JSON=
{
    "buyer_id": "15",
    "timestamp": "2026-11-07 00:43:29"
}
```
- 伺服器回傳JSON，顯示成功與否
### -- 接受訂單 Delivery (processing)
- POST
- 路徑: `/api/process_order`
- ! 需要 一般使用者 **access token**
- access token為 **deliverer_id**
- 傳送到伺服器的JSON範例:
```JSON=
{
    "buyer_id": "14",
    "timestamp": "2026-11-07 00:43:29"
}
```
- #### 說明
    - 將對應訂單狀態改為`PROCESSING`
    - 更改對應`Delivery`資料的`deliverer_id`
    - 只有狀態為`PENDING`的訂單可被承接

- 伺服器回傳JSON，顯示成功與否
### -- 完成訂單 Delivery (complete)
- POST
- 路徑: `/api/complete_order`
- ! 需要 一般使用者 **access token**
- access token為 **deliverer_id**
- 傳送到伺服器的JSON範例:
```JSON=
{
    "buyer_id":"14"
    "timestamp": "2026-11-07 00:43:29"
}
```
- #### 說明
    - 將對應訂單狀態改為`COMPLETED`
    - 只有狀態為`PROCESSING`的訂單可被完成

- 伺服器回傳JSON，顯示成功與否
### -- 放棄訂單 Delivery 
- POST
- 路徑: `/api/abandon_order`
- ! 需要 一般使用者 **access token**
- access token為 **deliverer_id**
- 傳送到伺服器的JSON範例:
```JSON=
{
    "buyer_id":"15",
    "timestamp": "2026-11-07 00:43:29"
}
```
- #### 說明
    - 將對應`Delivery`資料的`deliverer_id`改為`null`
    - 將對應訂單狀態改為`PENDING`
    - 只有狀態為`PROCESSING`的訂單可被放棄
- 伺服器回傳JSON，顯示成功與否
### -- 創建/查詢訂單 Delivery 的 QR code token
- POST
- 路徑: `/api/get_order_QRcode`
- ! 需要 一般使用者 **access token**
- access token為 **buyer_id**
- 傳送到伺服器的JSON範例:
```JSON=
{
	"timestamp":"2026-11-25 00:13:10"
}
```
- 伺服器回傳JSON範例
```JSON=
{
    "message": "取得 QR code token 成功",
    "qr_code": {
        "buyer_id": 14,
        "qr_token": "HBbD5Rykz-m5L43N662KaahfnEBcjMooyRSjO-pneN4",
        "timestamp": "2026-11-25 00:13:10"
    },
    "success": true
}
```
### -- 設定訂單 Delivery 時限
- POST
- 路徑: `/api/set_order_deadline`
- ! 需要 一般使用者 **access token**
- access token為 **buyer_id**
- 傳送到伺服器的JSON範例:
```JSON=
{
    "timestamp": "2026-12-13 17:00:00",
    "deadline": "2026-12-13 18:00:00"
}
```
伺服器回傳JSON成功範例:
```JSON=
{
    "success": true,
    "message": "訂單時限設定成功",
    "order_deadline": {
        "buyer_id": 1,
        "timestamp": "2026-12-13 17:00:00",
        "deadline": "2026-12-13 18:00:00"
    }
}
```
- 只有在設定的deadline晚於當前時間的五分鐘，才會成功。
### -- 查詢訂單 Delivery 時限
- POST
- 路徑: `/api/view_order_deadline`
- 傳送到伺服器的JSON範例:
```JSON=
{
    "buyer_id": 1,
    "timestamp": "2026-12-13 17:00:00"
}
```
伺服器回傳JSON成功範例:
```JSON=
{
    "success": true,
    "message": "查詢訂單時限成功",
    "order_deadline": {
        "buyer_id": 1,
        "timestamp": "2026-12-13 17:00:00",
        "deadline": "2026-12-13 18:00:00"
    }
}
```
### -- 結算訂單 Delivery (餐點送達)
- POST
- 路徑: `/api/delivery_payment`
- ! 需要 一般使用者 **access token**
- access token為 **deliverer_id**
- 傳送到伺服器的JSON範例:
```JSON=
{
    "buyer_id":"14"
    "qr_token": "HBbD5Rykz-m5L43N662KaahfnEBcjMooyRSjO-pneN4"
}
```
- 伺服器回傳JSON成功範例:
```JSON=
    "message": "訂單結算成功",
    "order": {
        "buyer_id": 14,
        "deliverer_id": 15,
        "delivery_fee": "10.00",
        "meals_cost": "620",
        "timestamp": "2026-11-25 00:13:10",
        "total_cost": "630.00"
    },
    "success": true,
    "wallets": {
        "buyer_balance": "470.00",
        "deliverer_balance": "630.00"
    }
}
```
- 說明
    - 付款成功後，系統會自動刪除QR code token
    - 成功後，對應的每個orders中的餐點狀態改為complteted
## 聊天訊息
### -- 發送訊息
- POST
- 路徑: `/api/post_msg`
- ! 需要 一般使用者 **access token**
- 傳送到伺服器的JSON範例:
```JSON=
{
    "receiver_id":2,
    "msg": "你好！"
}
```
- 伺服器回傳JSON，顯示成功與否
### -- 查詢雙方所有聊天訊息
- POST
- 路徑: `/api/get_all_msg`
- ! 需要 一般使用者 **access token**
- 傳送到伺服器的JSON範例:
```JSON=
{
    "receiver_id":12,
}
```
- 伺服器回傳JSON範例
```JSON=
{
    "success": true,
    "message": "取得聊天紀錄成功",
    "sender_id": 1,
    "receiver_id": 2,
    "messages": [
        {
            "sender_id": 1,
            "receiver_id": 2,
            "time_stamp": "2026-12-04 21:30:15",
            "msg": "你好！"
        },
        {
            "sender_id": 2,
            "receiver_id": 1,
            "time_stamp": "2026-12-04 21:30:20",
            "msg": "你好！"
        },
        {
            "sender_id": 1,
            "receiver_id": 2,
            "time_stamp": "2026-12-04 21:31:00",
            "msg": "最近過得如何？"
        }
    ]
}
```
### -- 查詢對特定使用者最後一次傳送的訊息
- POST
- 路徑: `/api/create_wallet`
- ! 需要 一般使用者 **access token**
- 傳送到伺服器的JSON範例:
```JSON=
{
    "receiver_id":12,
}
```
- 伺服器回傳JSON範例
```JSON=
{
    "success": true,
    "message": "取得聊天紀錄成功",
    "sender_id": 1,
    "receiver_id": 2,
    "messages": [
        {
            "sender_id": 1,
            "receiver_id": 2,
            "time_stamp": "2026-12-04 21:31:00",
            "msg": "最近過得如何？"
        }
    ]
}
```
## 錢包
### -- 查詢錢包餘額
- GET
- 路徑: `/api/view_wallet`
- ! 需要 一般使用者 **access token**
- 伺服器回傳JSON範例
```JSON=
{
    "message": "查詢錢包成功",
    "success": true,
    "wallet": {
        "balance": "100.00",
        "user_id": 14
    }
}
```
### -- 創建錢包
- POST
- 路徑: `/api/create_wallet`
- ! 需要 一般使用者 **access token**
- 傳送到伺服器的JSON範例:
```JSON=
{
    "user_id": 1
}
```
- 伺服器回傳JSON，顯示成功與否
### -- 錢包加值
- POST
- 路徑: `/api/add_money`
- ! 需要 管理者 **access token**
- 傳送到伺服器的JSON範例:
```JSON=
{
	"user_id":"14",
    "amount":"100"
    
}
```
- 伺服器回傳JSON，顯示成功與否
