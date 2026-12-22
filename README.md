# 海大餐飲外送系統：點餐與外送流程整合

## 12/22 完整操作 Demo

[觀看影片〈一份早餐，從下單到送達〉](docs/evidence/demo-20261222/ntou-delivery-demo.mp4)（2 分 28 秒，附繁體中文字幕）｜[下載 MP4](docs/evidence/demo-20261222/ntou-delivery-demo.mp4?raw=true)

小晴在圖書館點了兩份鮪魚蛋餅和一杯冰豆漿。影片從註冊、儲值和下單開始，接著切到外送員的畫面，示範接單、用聊天室約取餐地點，以及交餐時用 QR Code 結算。最後回到買家頁面留下評價，再從管理後台核對餐點銷量和營業額。

這次使用獨立測試資料庫，由電腦讀取 QR Code，影片中已遮住付款碼。

---

盧益甫｜Iteration 2 整合紀錄

我接著組員的接單大廳、點餐與訂單頁往下整合。現在可以從選餐、購物車與地址下單，再進入接單大廳。買家可以追蹤訂單和確認收餐；外送員則能查看、棄單或完成自己接下的訂單。頁面保留組員原有設計，這次補上現有 API 串接、資料核對與錯誤恢復。

## 11/25：點餐到接單完整流程

[完整測試影片](docs/evidence/checkout-flow-20261125/點餐到接單完整測試.mp4)長 148.64 秒。這輪用本機 Vite 前端連到實際遠端後端，買家 #20 建立兩張單，分別由 #21、#22 承接；測過舊卡片重複接單的 `409`、棄單再接回、外送員完成及買家確認收餐。最後查詢的三筆餐點明細都是 `completed`，兩邊頁面也會定時更新。

前端模擬回歸 **20/20**、接單大廳輪詢測試 **14/14**、typecheck 與 build 都通過。原有資料的 API 可見欄位前後比對一致。實際操作、模擬錯誤和本機試跑各自的範圍，見[完整聯測紀錄](docs/checkout-integration.md)。

這次前端仍跑在 localhost，尚未部署成公開網站；影片的 `409` 是先後重複接單，不能代表遠端同時競爭測試。JWT、角色授權、收餐碼與雙方確認規則還沒串接。

## 11/23：接單大廳自動更新

接單大廳現在每 15 秒會重新查詢，待接清單和「我的已接訂單」都會一起更新，不用一直按重新整理。更新時原本的卡片會留著；有人接走訂單，下一輪就會從待接清單移除。

這次接著 `main`（`126b9cc`）修改，沿用組員已經合併的前後端。本機測試的結果、截圖和重跑方式放在[定時更新紀錄](docs/acceptance-auto-refresh.md)。

## Demo 與設計資料

- [11/25 完整流程影片：148.64 秒，點餐、接單與完成](docs/evidence/checkout-flow-20261125/點餐到接單完整測試.mp4)
- [11/25 串接、恢復方式與後端待辦](docs/checkout-integration.md)
- [11/15 接單 Demo：88 秒，含雙頁操作、已接清單與本機資料庫查詢](docs/evidence/demo-accepted-orders-20261115/接單流程與例外情況.mp4)
- [接單設計與測試補充 PDF](docs/接單設計與測試-更新版.pdf)
- [API、資料模型、接單流程與狀態圖](docs/acceptance-handoff.md)
- [測試結果與紀錄](docs/acceptance-checklist.md)
- [影片時間軸與報告講稿](docs/acceptance-demo.md)
- [本機啟動與重跑測試](docs/acceptance-runbook.md)
- [11/15 補測結果與還需要串接的地方](docs/acceptance-integration.md)
- [11/15 資料庫與操作 bug：修正內容、測試和待確認事項](docs/acceptance-bug-review.md)

11/15 的 88 秒影片把 #2、#3 的接單頁放在一起：#2 先接買家 #1 的單，#3 接同一張時出現紅字，再改接買家 #4 的單。兩邊重新整理後，都能在「我的已接訂單」看到各自的餐點。接著切到本機資料庫重新查詢，確認兩張單分別由 #2、#3 接走；最後也測了連線中斷和恢復。

該輪訂單的時間由下單 API 產生，影片裡是 `2026-11-15 22:01:25`。完整操作、查詢結果和更早的紀錄都放在[影片說明](docs/acceptance-demo.md)。

## 11/14～11/15 本機測試紀錄

以下結果使用當輪本機程式與隔離 MySQL；遠端部署的 commit 尚未確認，不能直接套用這些行鎖與併發結論。

11/15 晚上修完這批 bug 後，後端三組共 50/50 通過，雙頁聯測 8/8、另外查回的四張訂單也都正確。前端回應與版面檢查 13/13、typecheck 和 build 同樣通過。哪些是實際 API 操作、哪些是刻意模擬錯誤，以及還沒接上的地方，放在[本輪檢查紀錄](docs/acceptance-bug-review.md)。88 秒影片是這輪修正前錄的，新的 bug 測試另留紀錄與截圖。

新增已接清單時的前一輪結果仍保留在[聯測紀錄](docs/acceptance-integration.md)，當時為雙頁 8/8、四張資料庫查詢一致；更早的 11/15 後端測試為 12/12。

2026-11-14 跑的測試都通過了：後端 10/10、前端 16/16、本機資料庫設定檢查 5/5，typecheck 和 build 也通過。

我用 MySQL 跑了 10 輪兩人同時搶同一張單的測試，每輪都只有一人接成功，另一人收到 `409`，不會把同一張單接走兩次。另外也用一份程式副本拿掉接單鎖，確認測試能抓出重複接單的問題。

前端除了測實際的 API，也有模擬錯誤回應，檢查畫面會不會正確提示。各項測法、結果和還沒測的部分都寫在[測試紀錄](docs/acceptance-checklist.md)。

## 怎麼開啟頁面

啟動後，`/` 是點餐頁，`/login.html` 是登入／註冊，`/buyer-orders.html` 是我的訂單，`/driver.html` 是接單大廳，`/deliverer-orders.html` 是我的外送單，`/reviews.html` 是餐廳評價，`/admin.html` 是數據分析和管理區。本機 MySQL、Python 與前端套件準備沿用[啟動說明](docs/acceptance-runbook.md)。

前端預設連到共用後端 `https://api.deliverysystembackendntouse11511.dpdns.org`。要連自己電腦的後端，啟動前先設定 `NTOU_API_TARGET`（PowerShell：`$env:NTOU_API_TARGET="http://127.0.0.1:5000"`）。

## 登入與帳號

- 已經不用示範帳號：下單、接單、結算、留評價都要先登入，看菜單和評價不用登入。
- 一般使用者在登入頁自己註冊，第一次登入時會自動建立錢包。
- 管理員帳號是 `admin`／`admin`（共用伺服器上已經建立）。管理員在 `/admin.html` 的管理區可以儲值、管理餐廳和餐點、刪除使用者和訂單。
- 自己架後端時沒有管理員：先在登入頁註冊一個 `admin`（密碼 `admin`），再到 MySQL 執行：

  ```sql
  INSERT INTO admins (user_id) SELECT user_id FROM users WHERE user_name = 'admin';
  ```

- 訂單送到時，買家在「我的訂單」出示 QR code，外送員用手機掃描後按「結算」，會從買家錢包扣款。買家錢包不夠時，請管理員先儲值。

## 部署

`npm run build` 之後，把 `frontend/dist` 上傳到 Netlify。`frontend/public/_redirects` 會把 `/api` 轉給共用後端，所以不用改後端的 CORS 設定。
