# 海大餐飲外送系統

[開啟海大食堂](https://ntou-delivery.netlify.app/) · [觀看完整 Demo](docs/evidence/demo-20261222/ntou-delivery-demo.mp4) · [後端 API 說明](backend/README.md)

「海大食堂」讓同學在校園裡互相幫忙帶餐。想請人送餐時，選好餐點、填上交餐地點就能下單。剛好要去買飯的同學，也可以用同一個帳號到接單大廳，順路幫別人帶餐。

## 操作示範

[一份早餐，從下單到送達](docs/evidence/demo-20261222/ntou-delivery-demo.mp4)（2 分 28 秒，附繁體中文字幕） · [下載 MP4](docs/evidence/demo-20261222/ntou-delivery-demo.mp4?raw=true)

小晴在圖書館點了兩份鮪魚蛋餅和一杯冰豆漿。影片從註冊、儲值和下單開始，接著切到外送員的畫面，示範接單、用聊天室約交餐地點，以及交餐時用 QR Code 結算。最後回到買家頁面留下評價，再從管理後台核對餐點銷量和營業額。

影片使用獨立測試資料庫，由電腦讀取 QR Code，畫面已遮住付款碼。

## 從點餐到送達

不用登入就能看菜單和[餐廳評價](https://ntou-delivery.netlify.app/reviews.html)。要在同一台電腦上試跑完整流程，請準備兩個帳號，分別用一般視窗和無痕視窗[註冊或登入](https://ntou-delivery.netlify.app/login.html)，避免兩個分頁共用登入狀態。

1. **準備錢包**　第一次登入時，系統會自動建立錢包。先確認買家餘額足夠支付餐費和外送費，若有不足，請管理員協助儲值。
2. **買家下單**　選好餐點，填寫送餐地址。每張訂單收 10 元外送費，接單時限可選 30 分鐘、60 分鐘或不設定。有人接單前，買家可以取消訂單。
3. **外送員接單**　用另一個帳號進入[接單大廳](https://ntou-delivery.netlify.app/driver.html)。大廳每 15 秒更新一次，不能接自己的訂單。接單後，雙方可以在訂單頁聊天，確認交餐地點。
4. **交餐結算**　有人接單後，買家就能在[我的訂單](https://ntou-delivery.netlify.app/buyer-orders.html)出示 QR Code。外送員交餐時用手機掃碼，或把代碼貼到[我的外送單](https://ntou-delivery.netlify.app/deliverer-orders.html)，按「結算」。結算成功後，系統會把餐費和外送費從買家錢包轉到外送員錢包，訂單也會顯示「已完成」。
5. **留下評價**　買家回到餐廳菜單下方，選擇星等並填寫評論。所有餐廳的評價都可以在「餐廳評價」查看。

系統依送餐地址中的校內地名估算送達時間，例如圖書館約 20 分鐘、宿舍約 25 分鐘。地址裡找不到對應地名時，預設為 22 分鐘。這個時間包含備餐和步行，和買家設定的接單時限分開計算。

## 管理員入口與數據分析

管理員登入後，開啟[數據分析與管理區](https://ntou-delivery.netlify.app/admin.html)，往下捲到「管理區」就能替使用者儲值、新增或刪除餐廳和餐點，也能刪除使用者或訂單。共用環境的測試帳號見[後端說明](backend/README.md#說明)。

首頁的「管理員入口」位於「餐廳評價」旁，只有管理員登入後才會顯示。訪客與一般帳號直接開啟 `/admin.html` 仍可查看統計圖表，管理操作由後端檢查權限。

- **各餐廳營業額**只計入已完成訂單，按目前菜單價格計算，不含外送費。例如餐費 110 元、外送費 10 元，錢包結算 120 元，餐廳營業額計入 110 元。
- **熱門餐點前 5 名**按份數排名，排除已取消的訂單。
- **每日訂單數**顯示最近有訂單的 7 天。另一張「訂單狀態」圖則列出待接單、外送中、已完成和已取消的筆數。

## 開發與部署

前端使用 Vue 3、TypeScript 和 Vite，後端使用 Flask、JWT 和 MySQL。

### 啟動前端

Node.js 版本需符合 [`package.json`](frontend/package.json) 的 `^22.18.0 || >=24.12.0`。在專案根目錄執行以下指令，再開啟 Vite 顯示的網址。

```sh
cd frontend
npm ci
npm run dev
```

Vite 預設連到共用後端，送出訂單或修改資料會影響其他人的測試。若要使用自己的後端，請在 `frontend` 目錄改用以下指令啟動。

```sh
NTOU_API_TARGET=http://127.0.0.1:5000 npm run dev
```

PowerShell 請先執行 `$env:NTOU_API_TARGET="http://127.0.0.1:5000"`，再執行 `npm run dev`。

### 啟動自己的後端

1. 先在 MySQL 建立測試資料庫。進入 `backend` 目錄並啟用 Python 虛擬環境，執行 `python -m pip install -r requirements.txt Flask-JWT-Extended`。
2. 參考 [`backend/.env.example`](backend/.env.example) 建立 `backend/.env`，填入 `DB_HOST`、`DB_PORT`、`DB_USER`、`DB_PASSWORD` 和 `DB_NAME`，並另設 `JWT_SECRET_KEY`。執行 `python server.py` 後，Flask 會建立資料表並在 5000 埠啟動。
3. 在連到這個後端的登入頁註冊測試帳號，再到該資料庫將帳號加入 `admins`。以下以帳號 `demo_admin` 為例。重新整理首頁後，即可從管理區建立餐廳和餐點。

```sql
INSERT INTO admins (user_id) SELECT user_id FROM users WHERE user_name = 'demo_admin';
```

接單逾時的自動取消另需排程，單獨啟動 `server.py` 不會執行這項工作。

### 建置前端

在 `frontend` 執行 `npm run build`，會同時檢查 TypeScript 型別並產生 `dist`。Netlify 部署目錄為 `frontend/dist`，線上的 `/api` 由 [`_redirects`](frontend/public/_redirects) 轉送至共用後端。修改 `NTOU_API_TARGET` 只影響 Vite 開發環境。

## 延伸閱讀

[12 月後端修正紀錄](docs/20261220修正.md) · [11 月測試影片、設計資料與聯測紀錄](https://github.com/ChangChangHung/NTOU_DeliverySystem/blob/d542944dca76784e7eb9b51af7d5b61463523088/README.md)
