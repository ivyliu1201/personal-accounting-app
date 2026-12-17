# 系統架構

## 1. 執行架構

```text
使用者瀏覽器
  -> Vue 3 前端（Cloudflare Pages）
  -> /api/...（Cloudflare Worker）
       -> Supabase Postgres
       -> AI 分類服務（classifier/，Cloud Run）
```

使用者以 Google 登入後，前端透過 Firebase Web SDK 取得 ID token，依 [API 通用規則](03-api.md#1-通用規則)送出請求。

- [App.vue](../frontend/src/App.vue) 監聽登入狀態，控制頁面與對話框切換，並在寫入成功後呼叫頁面公開的方法更新資料。
- [HomeView](../frontend/src/views/HomeView.vue) 載入今日紀錄與本月統計。[HistoryView](../frontend/src/views/HistoryView.vue) 管理查詢條件、分頁、區間統計與年度趨勢。切換頁面時，Vue 的 `KeepAlive` 保留表單草稿與查詢狀態。
- [畫面元件](../frontend/src/components/) 處理表單驗證、解析預覽、帳目寫入、明細與圖表。各表單透過 [composables](../frontend/src/composables/) 共用收支類別與提示訊息。

登入驗證：

```text
使用者瀏覽器
  -> Firebase Authentication Google 登入
  -> Firebase ID token
  -> Worker 驗證 token
  -> Worker 使用 Firebase uid 作為 user_id
```

憑證邊界：

- 前端只持有 Firebase Web 設定，不直接存取 Supabase 或分類服務。
- Worker 從 Worker secrets 或本機 `.env` 取得 Supabase service role key 與分類服務 token。分類服務從執行環境讀取同一個 token。

## 2. Worker 與資料存取

| 模組 | 職責 |
| --- | --- |
| [index.ts](../worker/src/index.ts) | 分派路由、處理跨來源請求，將結果與錯誤轉為 HTTP 回應。 |
| [auth.ts](../worker/src/auth.ts) | 以 Firebase 公開金鑰驗證簽章，核對簽發者、受眾、uid 與電子郵件。 |
| [db.ts](../worker/src/db.ts) | 以 Worker 的服務密鑰建立 Supabase 用戶端。 |
| [categories.ts](../worker/src/categories.ts) | 合併預設與個人類別，依使用次數排序。 |
| [transactions.ts](../worker/src/transactions.ts) | 驗證帳目、查找或建立類別、讀寫帳目、彙總收支與趨勢。 |
| [aiQuickAdd.ts](../worker/src/aiQuickAdd.ts) | 呼叫分類服務、解析日期、對應類別並產生預覽。 |
| [aiFeedback.ts](../worker/src/aiFeedback.ts) | 比對建議與最終帳目，組成回饋資料。 |

Worker 以驗證後的 Firebase uid 限制個人資料存取，詳見[資料隔離規則](04-database.md#6-資料隔離)。

## 3. 批次寫入與快速新增

1. 登入後與開啟快速新增時，前端在背景呼叫 [Worker 預熱端點](03-api.md#post-apiaiwarmup)，5 分鐘內最多呼叫一次。Worker 驗證身分後，以 `ctx.waitUntil` 在背景向分類服務的公開端點 `GET /` 發送請求。預熱失敗不影響登入或開啟視窗。
2. 使用者送出自然語句後，前端呼叫 [Worker 解析端點](03-api.md#post-apiaiquick-addparse)。Worker 呼叫分類服務，從各片段解析日期，並依可用類別、個人修正與既有帳目備註調整建議。無法對應的類別列為自訂類別建議。
3. 使用者確認預覽後，前端透過與手動新增相同的[批次端點](03-api.md#6-批次新增帳目)送出資料。Worker 先驗證整批，再逐筆取得或建立類別並寫入帳目。若中途寫入失敗，已建立的帳目仍會保留，該批不寫入回饋。
4. 整批帳目建立成功後，Worker 才記錄建議與最終內容的差異。[回饋表](04-database.md#4-ai_quick_add_feedback)寫入失敗不會回滾已建立的帳目，避免訓練資料收集影響記帳。

### AI 分類服務介面

[分類服務](08-classifier.md)是 `classifier/` 中的 FastAPI 服務，依金額將自然語句拆成帳目，再以 scikit-learn 邏輯迴歸模型逐筆分類，不存取資料庫，也不處理使用者類別。

Worker 呼叫 `POST {AI_CATEGORY_SERVICE_URL}/parse`，以 JSON 傳送 `{ "text": "..." }`，並須附上 `Authorization: Bearer <AI_CATEGORY_SERVICE_TOKEN>`。若 Worker 未設定 `AI_CATEGORY_SERVICE_TOKEN` 或其值與分類服務不符，分類服務會回傳 `401`。

| 回應欄位 | 內容 |
| --- | --- |
| `items[]` | 每筆包含 `sourceText`、`itemText`、`amount`、`modelType`、`modelCategory`、`modelLabel`、`confidence`、`needsReview`。 |
| `unparsedItems[]` | 未解析的文字片段。 |

Worker 每次呼叫分類服務最多等待 15 秒。預熱只嘗試一次，解析請求依下列規則重試。

- 逾時、網路錯誤或 HTTP 5xx 時，最多共嘗試 2 次。第二次仍遇到上述錯誤時，Worker 回傳 `503`。
- 分類服務回傳 4xx 時不重試，Worker 回傳 `500`。

模型、訓練、評估與部署見[AI 分類服務](08-classifier.md)。
